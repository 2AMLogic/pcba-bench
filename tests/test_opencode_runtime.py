"""OpenCode 1.19.6 shape and an optional real, offline native import/export round trip."""

from contextlib import closing
import copy
import json
import os
from pathlib import Path
import runpy
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "judging"))
verifier = runpy.run_path(str(ROOT / "judging/verify-opencode-runtime"))
verify = verifier["verify"]
MODEL = {"providerID": "zai-coding-plan", "modelID": "glm-5.3"}
SID = "ses_12345678901234567890123456"
START = 1735000000000


def sample(cwd, project, sid=SID, parent=None):
    suffix = sid[-4:]
    user, assistant = ["msg_" + p + "0" * 21 + suffix for p in ("1", "2")]
    session = {
        "id": sid,
        "projectID": project,
        "directory": str(cwd),
        "version": "1.19.6",
        "slug": "fixture",
        "title": "Offline fixture",
        "time": {"created": START, "updated": START + 20},
    }
    if parent:
        session["parentID"] = parent
    user_info = {
        "id": user,
        "sessionID": sid,
        "role": "user",
        "model": MODEL,
        "agent": "build",
        "time": {"created": START},
    }
    assistant_info = {
        "id": assistant,
        "sessionID": sid,
        "role": "assistant",
        "parentID": user,
        **MODEL,
        "path": {"cwd": str(cwd), "root": str(cwd)},
        "agent": "build",
        "mode": "build",
        "time": {"created": START + 2, "completed": START + 20},
        "finish": "stop",
        "cost": 0,
        "tokens": {
            "input": 1,
            "output": 1,
            "reasoning": 0,
            "cache": {"read": 0, "write": 0},
        },
    }
    parts = [
        {
            "id": "prt_" + str(n) + "0" * 21 + suffix,
            "sessionID": sid,
            "messageID": assistant,
            "type": k,
        }
        for n, k in enumerate(("step-start", "text", "step-finish"))
    ]
    parts[1]["text"] = (
        "fixture " * 40000
    )  # above the size at which the native pipe truncated
    parts[2].update(reason="stop", cost=0, tokens=assistant_info["tokens"])
    return {
        "info": session,
        "messages": [
            {"info": user_info, "parts": []},
            {"info": assistant_info, "parts": parts},
        ],
    }


class OpenCodeRuntime(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.cwd = self.root / "review"
        self.cwd.mkdir()
        self.data = self.root / "data"
        (self.data / "opencode").mkdir(parents=True)
        self.db = self.data / "opencode/opencode.db"
        self.log = self.root / "turn.jsonl"
        self.exe = self.root / "opencode"
        self.exe.write_text(
            f"#!{sys.executable}\n"
            "import os,pathlib,stat,sys\n"
            "p=pathlib.Path(os.environ['XDG_DATA_HOME']) / (sys.argv[-1]+'.json')\n"
            "raw=p.read_bytes()\n"
            "sys.stdout.buffer.write(raw if stat.S_ISREG(os.fstat(1).st_mode) else raw[:65536])\n"
        )
        self.exe.chmod(0o755)
        self.session = sample(self.cwd, "fixture-project")
        with closing(sqlite3.connect(self.db)) as db, db:
            db.executescript("""
                CREATE TABLE session(id,parent_id,directory,project_id,version,time_created,time_updated);
                CREATE TABLE project(id,worktree);
                CREATE TABLE message(id,session_id,data);
                CREATE TABLE part(id,message_id,session_id,data);
            """)
            db.execute(
                "INSERT INTO project VALUES(?,?)", ("fixture-project", str(self.cwd))
            )
        self.add(self.session)
        self.log.write_text(
            "".join(
                json.dumps(
                    {
                        "type": event,
                        "timestamp": START + 2 + i,
                        "sessionID": SID,
                        "part": p,
                    }
                )
                + "\n"
                for i, (event, p) in enumerate(
                    zip(
                        ("step_start", "text", "step_finish"),
                        self.session["messages"][1]["parts"],
                    )
                )
            )
        )

    def add(self, row):
        info = row["info"]
        (self.data / (info["id"] + ".json")).write_text(json.dumps(row))
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute(
                "INSERT INTO session VALUES(?,?,?,?,?,?,?)",
                (
                    info["id"],
                    info.get("parentID"),
                    info["directory"],
                    info["projectID"],
                    info["version"],
                    info["time"]["created"],
                    info["time"]["updated"],
                ),
            )
            for msg in row["messages"]:
                m = msg["info"]
                db.execute(
                    "INSERT INTO message VALUES(?,?,?)",
                    (m["id"], m["sessionID"], json.dumps(m)),
                )
                db.executemany(
                    "INSERT INTO part VALUES(?,?,?,?)",
                    (
                        (p["id"], m["id"], m["sessionID"], json.dumps(p))
                        for p in msg["parts"]
                    ),
                )

    def run_check(self):
        return verify(self.data, self.cwd, SID, [self.log], str(self.exe), "glm-5.3")

    def test_native_projection_golden_sha256(self):
        # Fixed locations, native 1.19.6 session timestamps, user association and
        # assistant metadata make the receipt interoperable across implementations.
        fixture = sample(Path("/fixture/review"), "fixture-project")
        msg = fixture["messages"][1]["info"]
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("UPDATE session SET directory=?", ("/fixture/review",))
            db.execute(
                "UPDATE message SET data=? WHERE id=?", (json.dumps(msg), msg["id"])
            )
        sessions, _, messages, users, _ = verifier["native_database"](self.data)
        digest, _ = verifier["projection_digest"](sessions, messages, users)
        self.assertEqual(
            digest, "223a4e681dd6c64b0584eb5083af442158378b92adf6da5c347c819f31923b67"
        )
        sessions[0]["time_updated"] += 1
        changed, _ = verifier["projection_digest"](sessions, messages, users)
        self.assertNotEqual(digest, changed)

    def test_bound_native_bundle_and_process(self):
        subprocess.run(
            ["git", "init", "-q", "-b", "judge/run--00000001", str(self.cwd)],
            check=True,
        )
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=fixture@localhost",
                "commit",
                "--quiet",
                "--allow-empty",
                "-m",
                "Fixture",
            ],
            cwd=self.cwd,
            check=True,
        )
        bundle = self.root / "verdict.bundle"
        subprocess.run(
            ["git", "bundle", "create", bundle, "refs/heads/judge/run--00000001"],
            cwd=self.cwd,
            check=True,
        )
        clock = self.log.with_suffix(".process.json")
        clock.write_text(
            json.dumps(
                {"started_epoch": START / 1000, "ended_epoch": START / 1000 + 0.05}
            )
        )
        receipt = verify(
            self.data, self.cwd, SID, [self.log], str(self.exe), "glm-5.3", bundle
        )
        self.assertEqual(receipt["run_id"], "run--00000001")
        self.assertEqual(
            receipt["verdict_commit"],
            subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=self.cwd, text=True
            ).strip(),
        )
        self.assertEqual(len(receipt["private_evidence_sha256"]), 64)
        self.assertEqual(len(receipt["bundle_sha256"]), 64)
        clock.write_text(json.dumps({"started_epoch": 0, "ended_epoch": 10}))
        with self.assertRaisesRegex(ValueError, "process interval"):
            verify(
                self.data, self.cwd, SID, [self.log], str(self.exe), "glm-5.3", bundle
            )

    def test_full_regular_file_export(self):
        self.assertEqual(
            self.run_check()["assistant_message_counts"], {"zai-coding-plan/glm-5.3": 1}
        )
        self.assertNotIn(str(self.cwd), json.dumps(self.run_check()))

    def test_wrong_assistant_or_missing_model_even_when_request_is_correct(self):
        for replacement in (
            {"modelID": "other"},
            {"providerID": "other"},
            {"modelID": None},
        ):
            with self.subTest(change=replacement):
                data = copy.deepcopy(self.session)
                msg = data["messages"][1]["info"]
                msg.update(replacement)
                (self.data / (SID + ".json")).write_text(json.dumps(data))
                with closing(sqlite3.connect(self.db)) as db, db:
                    db.execute(
                        "UPDATE message SET data=? WHERE id=?",
                        (json.dumps(msg), msg["id"]),
                    )
                with self.assertRaises(ValueError):
                    self.run_check()

    def test_helper_checked_even_without_parent_stream_event(self):
        row = sample(self.cwd, "fixture-project", SID[:-4] + "9876", parent=SID)
        self.add(row)
        self.assertEqual(self.run_check()["assistant_messages"], 2)
        m = row["messages"][1]["info"]
        m["modelID"] = "other"
        (self.data / (row["info"]["id"] + ".json")).write_text(json.dumps(row))
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("UPDATE message SET data=? WHERE id=?", (json.dumps(m), m["id"]))
        with self.assertRaisesRegex(ValueError, "provider or model"):
            self.run_check()

    def test_archive_sqlite_disagreement(self):
        self.session["messages"][1]["info"]["modelID"] = "other"
        (self.data / (SID + ".json")).write_text(json.dumps(self.session))
        with self.assertRaisesRegex(ValueError, "disagree"):
            self.run_check()

    def test_truncated_export_fails_even_on_zero_exit(self):
        (self.data / (SID + ".json")).write_bytes(b'{"info":')
        with self.assertRaises(json.JSONDecodeError):
            self.run_check()

    def test_wrong_cwd_and_session(self):
        with self.assertRaises(ValueError):
            verify(self.data, self.root, SID, [self.log], str(self.exe), "glm-5.3")
        self.log.write_text(self.log.read_text().replace(SID, "ses_wrong"))
        with self.assertRaisesRegex(ValueError, "foreign"):
            self.run_check()

    def test_missing_completion_and_unrecorded_part(self):
        rows = self.log.read_text().splitlines()
        self.log.write_text("\n".join(rows[:-1]))
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.run_check()
        event = json.loads(rows[1])
        event["part"]["id"] = "prt_missing"
        self.log.write_text("\n".join([rows[0], json.dumps(event), rows[-1]]))
        with self.assertRaisesRegex(ValueError, "absent"):
            self.run_check()

    def test_real_1196_offline_import_export(self):
        executable = os.environ.get("OPENCODE_TEST_BINARY") or shutil.which("opencode")
        if not executable:
            self.skipTest(
                "install OpenCode 1.19.6 or set OPENCODE_TEST_BINARY for this integration test"
            )
        env = {
            "HOME": str(self.root),
            "PATH": os.environ["PATH"],
            "OPENCODE_DISABLE_AUTOUPDATE": "1",
            "OPENCODE_DISABLE_MODELS_FETCH": "1",
            **{
                f"XDG_{k}_HOME": str(self.root / ("native-" + k.lower()))
                for k in ("DATA", "CONFIG", "CACHE", "STATE")
            },
        }
        with patch.dict(os.environ, env, clear=True):
            if (
                subprocess.check_output([executable, "--version"], text=True).strip()
                != "1.19.6"
            ):
                self.skipTest(
                    "same-version integration fixture requires OpenCode 1.19.6"
                )
            subprocess.run(["git", "init", "--quiet", str(self.cwd)], check=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=Fixture",
                    "-c",
                    "user.email=fixture@localhost",
                    "commit",
                    "--quiet",
                    "--allow-empty",
                    "-m",
                    "Fixture",
                ],
                cwd=self.cwd,
                check=True,
            )
            project = subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=self.cwd, text=True
            ).strip()
            payload = self.root / "synthetic.json"
            payload.write_text(json.dumps(sample(self.cwd, project)))
            subprocess.run(
                [executable, "import", "--pure", payload],
                cwd=self.cwd,
                check=True,
                capture_output=True,
            )
            result = verify(
                Path(env["XDG_DATA_HOME"]),
                self.cwd,
                SID,
                [self.log],
                executable,
                "glm-5.3",
            )
            self.assertEqual(
                result["assistant_message_counts"], {"zai-coding-plan/glm-5.3": 1}
            )


if __name__ == "__main__":
    unittest.main()
