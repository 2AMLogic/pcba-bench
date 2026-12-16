"""OpenCode 1.19.6 shape and an optional real, offline native import/export round trip."""

from contextlib import closing
import copy
import hashlib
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
        self.fake_executable()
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

    def fake_executable(self, version="1.19.6"):
        # `--version` prints `version`; None makes it exit 1 without one.
        gate = "sys.exit(1)" if version is None else f"print({version!r}); sys.exit(0)"
        self.exe.write_text(
            f"#!{sys.executable}\n"
            "import os,pathlib,stat,sys\n"
            "if '--version' in sys.argv:\n"
            f"    {gate}\n"
            "p=pathlib.Path(os.environ['XDG_DATA_HOME']) / (sys.argv[-1]+'.json')\n"
            "raw=p.read_bytes()\n"
            "sys.stdout.buffer.write(raw if stat.S_ISREG(os.fstat(1).st_mode) else raw[:65536])\n"
        )
        self.exe.chmod(0o755)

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

    def test_unsupported_opencode_version_fails_before_any_session_read(self):
        self.assertEqual(self.run_check()["assistant_messages"], 1)
        absent = self.root / "absent"
        for version, reason in (
            ("2.1.3", "unsupported"),
            ("1.18.0", "unsupported"),
            ("1.20.0", "unsupported"),
            ("", "unparseable"),
            ("not-a-version", "unparseable"),
            (None, "unreadable"),
        ):
            with self.subTest(version=version):
                self.fake_executable(version)
                with self.assertRaisesRegex(
                    ValueError, f"OpenCode .* is {reason}.*; use 1\\.19\\.x"
                ):
                    verify(absent, self.cwd, SID, [self.log], str(self.exe), "glm-5.3")
        with self.assertRaisesRegex(ValueError, "is unreadable.*; use 1\\.19\\.x"):
            verify(
                absent, self.cwd, SID, [self.log], str(self.root / "missing"), "glm-5.3"
            )

    def test_cli_names_detected_and_supported_opencode_versions(self):
        self.fake_executable("2.1.3")
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "judging/verify-opencode-runtime"),
                "--session-id",
                SID,
                "--cwd",
                str(self.cwd),
                "--data-home",
                str(self.root / "absent"),
                "--opencode",
                str(self.exe),
                str(self.log),
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(proc.stdout, "")
        self.assertIn("OpenCode 2.1.3 is unsupported; use 1.19.x", proc.stderr)

    def test_judging_doc_states_the_runtime_supported_range(self):
        section = (ROOT / "JUDGING.md").read_text().split(
            "### Verify the OpenCode judge model"
        )[1].split("\n## ")[0]
        self.assertIn(
            f"OpenCode {verifier['SUPPORTED_RANGE']}", section.replace("`", "")
        )
        self.assertIn("2.x", section)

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


class ProviderFailures(unittest.TestCase):
    setUp = OpenCodeRuntime.setUp
    add = OpenCodeRuntime.add
    fake_executable = OpenCodeRuntime.fake_executable

    def failed_capture(self):
        data = copy.deepcopy(self.session)
        user, ordinary = data["messages"]
        turns = [[json.loads(line) for line in self.log.read_bytes().splitlines()]]
        clocks = []
        for n in range(3):
            start = START + 1000 * n
            clocks.append(
                {
                    "started_epoch": (start - 1) / 1000,
                    "ended_epoch": (start + 900) / 1000,
                    "exit": 1,
                }
            )
            if n:
                user = copy.deepcopy(user)
                user["info"].update(id=f"msg_user{n}", time={"created": start})
                data["messages"].append(user)
                turns.append([])
            error = {
                "name": "APIError",
                "data": {
                    "message": "Provider quota",
                    "statusCode": 429,
                    "isRetryable": True,
                    "responseHeaders": {
                        "x-test": "request",
                        "set-cookie": "private-fixture-cookie",
                    },
                    "responseBody": '{"error":{"code":"fixture","message":"quota"}}',
                    "metadata": {"url": "https://example.invalid"},
                },
            }
            info = copy.deepcopy(ordinary["info"])
            info.pop("finish")
            info.update(
                id=f"msg_failure{n}",
                parentID=user["info"]["id"],
                error=error,
                time={"created": start + 30, "completed": start + 90},
                cost=0,
                tokens={
                    "input": 0,
                    "output": 0,
                    "reasoning": 0,
                    "cache": {"read": 0, "write": 0},
                },
            )
            data["messages"].append({"info": info, "parts": []})
            safe_error = copy.deepcopy(error)
            safe_error["data"]["responseHeaders"]["set-cookie"] = "[redacted]"
            turns[-1].append(
                {
                    "sessionID": SID,
                    "type": "error",
                    "timestamp": start + 60,
                    "error": safe_error,
                }
            )
        return data, turns, clocks

    def replay(self, edit=None):
        data, turns, clocks = self.failed_capture()
        exported = copy.deepcopy(data)
        if edit:
            edit(data, exported, turns, clocks)
        with closing(sqlite3.connect(self.db)) as db, db:
            for table in ("part", "message", "session"):
                db.execute("DELETE FROM " + table)
        self.add(data)
        (self.data / (SID + ".json")).write_text(json.dumps(exported))
        paths = []
        for n, (events, proc) in enumerate(zip(turns, clocks), 1):
            path = self.root / f"{n:03}.jsonl"
            path.write_bytes(b"".join((json.dumps(e) + "\n").encode() for e in events))
            path.with_suffix(".process.json").write_text(json.dumps(proc))
            paths.append(path)
        return verify(self.data, self.cwd, SID, paths, str(self.exe), "glm-5.3")

    def test_mixed_and_failed_only_turns_preserve_output_and_raw_hashes(self):
        result = self.replay()
        self.assertEqual(result["schema"], 2)
        self.assertEqual(result["assistant_messages"], 1)
        self.assertEqual(
            result["assistant_message_counts"], {"zai-coding-plan/glm-5.3": 1}
        )
        self.assertEqual(set(result["nonresponding_api_errors"]), {"001", "002", "003"})
        native, _, _ = self.failed_capture()
        errors = [r["info"] for r in native["messages"] if r["info"].get("error")]
        for turn, info in zip(("001", "002", "003"), errors):
            clean = copy.deepcopy(info["error"])
            del clean["data"]["responseHeaders"]["set-cookie"]
            canonical = json.dumps(
                clean, sort_keys=True, separators=(",", ":")
            ).encode()
            self.assertEqual(
                result["nonresponding_api_errors"][turn],
                [
                    {
                        "native_message_id": info["id"],
                        "status_code": 429,
                        "error_sha256": hashlib.sha256(canonical).hexdigest(),
                        "native_created_ms": info["time"]["created"],
                        "native_completed_ms": info["time"]["completed"],
                        "cli_timestamp_ms": info["time"]["created"] + 30,
                    }
                ],
            )
            self.assertEqual(
                result["cli_trace_sha256"][turn],
                hashlib.sha256(
                    (self.root / (turn + ".jsonl")).read_bytes()
                ).hexdigest(),
            )
        self.assertEqual(len(result["private_evidence_sha256"]), 64)
        self.assertNotIn("private-fixture-cookie", json.dumps(result))
        self.assertNotIn("example.invalid", json.dumps(result))

        def unredacted(_sql, _exp, turns, _clocks):
            turns[0][-1]["error"]["data"]["responseHeaders"]["set-cookie"] = (
                "private-fixture-cookie"
            )

        self.assertEqual(
            self.replay(unredacted)["nonresponding_api_errors"],
            result["nonresponding_api_errors"],
        )

    def test_all_turns_with_only_provider_errors_cannot_issue_a_judge_receipt(self):
        def only_provider_errors(sql, exported, turns, _clocks):
            for source in (sql, exported):
                source["messages"] = [
                    row
                    for row in source["messages"]
                    if row["info"]["role"] == "user" or "error" in row["info"]
                ]
            for events in turns:
                events[:] = [event for event in events if event["type"] == "error"]

        with self.assertRaisesRegex(ValueError, "no completed main assistant response"):
            self.replay(only_provider_errors)

    def test_native_errors_with_model_output_or_wrong_identity_fail(self):
        mutations = [
            lambda x: x.update(cost=0.25),
            lambda x: x["tokens"].update(output=1),
            lambda x: x["tokens"]["cache"].update(read=-1),
            lambda x: x["tokens"].update(input=False),
            lambda x: x.update(finish="stop"),
            lambda x: x.update(content="model output"),
            lambda x: x.update(structured={"answer": "tool call"}),
            lambda x: x.update(role="tool"),
            lambda x: x.update(providerID="other"),
            lambda x: x.update(modelID="other"),
            lambda x: x.update(parentID="unrecognized"),
            lambda x: x["path"].update(cwd="/other"),
            lambda x: x["path"].update(text="output"),
            lambda x: x["time"].update(tool="call"),
            lambda x: x["time"].pop("completed"),
            lambda x: x["error"].update(name="Other"),
            lambda x: x["error"]["data"].update(statusCode=400),
            lambda x: x["error"]["data"].update(statusCode="429"),
            lambda x: x["error"]["data"].update(
                responseBody='{"choices":[{"text":"model output"}]}'
            ),
        ]
        for n, change in enumerate(mutations):

            def edit(sql, exp, _turns, _clocks):
                for x in (sql, exp):
                    change(x["messages"][2]["info"])

            with self.subTest(mutation=n), self.assertRaises((KeyError, ValueError)):
                self.replay(edit)

    def test_unexplained_sql_part_owner_in_quota_capture(self):
        self.replay()
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute(
                "INSERT INTO part VALUES(?,?,?,?)",
                ("prt_unknown", "msg_extra", SID, json.dumps({"type": "text"})),
            )
        with self.assertRaisesRegex(ValueError, "unexplained message"):
            verify(
                self.data,
                self.cwd,
                SID,
                sorted(self.root.glob("[0-9][0-9][0-9].jsonl")),
                str(self.exe),
                "glm-5.3",
            )

    def test_both_native_sources_and_exact_terminal_payload_required(self):
        def part(src):
            i = src["messages"][2]["info"]
            src["messages"][2]["parts"].append(
                {
                    "id": "prt_ghost",
                    "sessionID": SID,
                    "messageID": i["id"],
                    "type": "tool",
                }
            )

        mutations = [
            lambda db, exp, turns, clocks: part(db),
            lambda db, exp, turns, clocks: part(exp),
            lambda db, exp, turns, clocks: exp["messages"][2]["info"]["error"]["data"][
                "responseHeaders"
            ].update({"set-cookie": "another native value"}),
            lambda db, exp, turns, clocks: turns[0][-1]["error"]["data"][
                "responseHeaders"
            ].update({"set-cookie": "[REDACTED]"}),
            lambda db, exp, turns, clocks: turns[0][-1]["error"]["data"][
                "responseHeaders"
            ].update({"x-test": "different"}),
            lambda db, exp, turns, clocks: turns[0][-1]["error"]["data"][
                "responseHeaders"
            ].pop("set-cookie"),
            lambda db, exp, turns, clocks: turns[0][-1].update(part={"type": "text"}),
            lambda db, exp, turns, clocks: turns[0][-1].update(sessionID="ses_other"),
            lambda db, exp, turns, clocks: turns[0].append(turns[0][-1]),
            lambda db, exp, turns, clocks: turns[0].append(turns[0][0]),
            lambda db, exp, turns, clocks: turns[0].pop(-2),
        ]
        for n, mutation in enumerate(mutations):
            with self.subTest(mutation=n), self.assertRaises(ValueError):
                self.replay(mutation)

    def test_missing_or_ambiguous_native_rows_process_times_and_error_only_substitution(
        self,
    ):
        def duplicate(db, exp, turns, clocks):
            for src in (db, exp):
                dup = copy.deepcopy(src["messages"][2])
                dup["info"]["id"] += "copy"
                src["messages"].append(dup)

        def missing(db, exp, turns, clocks):
            for src in (db, exp):
                src["messages"].pop(2)

        def wrong_parent(db, exp, turns, clocks):
            for src in (db, exp):
                src["messages"][4]["info"]["parentID"] = src["messages"][0]["info"][
                    "id"
                ]

        mutations = [
            duplicate,
            missing,
            wrong_parent,
            lambda db, exp, turns, clocks: turns[0].__setitem__(
                slice(None), [turns[0][-1]]
            ),
            lambda db, exp, turns, clocks: turns[0].pop(),
            lambda db, exp, turns, clocks: turns[0][-1].update(timestamp=START - 10),
            lambda db, exp, turns, clocks: clocks[1].update(started_epoch=START / 1000),
            lambda db, exp, turns, clocks: clocks[1].update(exit=0),
            lambda db, exp, turns, clocks: clocks[1].pop("exit"),
            lambda db, exp, turns, clocks: clocks[1].update(
                ended_epoch=(START + 1000) / 1000
            ),
        ]
        for n, mutation in enumerate(mutations):
            with self.subTest(mutation=n), self.assertRaises(ValueError):
                self.replay(mutation)


if __name__ == "__main__":
    unittest.main()
