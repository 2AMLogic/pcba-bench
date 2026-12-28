"""Exercise the optional operator catalog at the grader and judge workflow entry points."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import flow  # noqa: E402

BOARD = "00-simple-led"
RID = "run--12345678"
ENV = "PCBA_BENCH_LCSC_SNAPSHOT"
RAW = b'{ "C123": {"status":"found","lcsc_stock":73}, "C456": {"status":"not_found"} }\r\n'


class FrozenCatalog(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.catalog = self.root / "private operator catalog.json"
        self.catalog.write_bytes(RAW)
        self.digest = hashlib.sha256(RAW).hexdigest()
        self.repo = self.root / "fixture"
        self.sub = self.repo / "submissions" / RID
        self.fab = self.sub / "deliverables" / BOARD / "fab"
        self.fab.mkdir(parents=True)
        self.bom = self.fab / "bom.csv"
        self.bom.write_text("Designator,LCSC\nR1,C123\nR2,C456\nR3,invalid\n")
        (self.sub / "run.json").write_text(json.dumps({"attempted": [BOARD], "minutes": 60}))
        fake = self.root / "kicad-version"
        fake.write_text("#!/bin/sh\nprintf '10.0.6\\n'\n")
        fake.chmod(0o755)
        kct = self.root / "kct"
        kct_version = flow.panel()["kicad_tools_version"]
        kct.write_text(f"#!/bin/sh\nprintf 'kicad-tools {kct_version}\\n'\n")
        kct.chmod(0o755)
        env = patch.dict(
            os.environ,
            {
                ENV: str(self.catalog),
                "KICAD_CLI": shutil.which("kicad-cli") or str(fake),
                "PCBA_BENCH_JUDGE_RUNS": str(self.root / "seats"),
                "PATH": str(self.root) + os.pathsep + os.environ["PATH"],
            },
        )
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("PCBA_BENCH_LCSC_SHA256", None)

    def grade(self, out, local=True):
        with patch.object(flow, "submission_dir", return_value=self.sub):
            return flow.run_grader(RID, out, local=local)

    def test_local_stock_and_evidence_replay_exactly(self):
        reports = []
        summaries = []
        for name in ("mechanical", "native-judge"):
            out = self.root / name
            out.mkdir()
            (out / ".parts-cache.json").write_text('{"C123":{"status":"found","lcsc_stock":291}}')
            with patch.object(subprocess, "run", wraps=subprocess.run) as called:
                bundle = self.grade(out)[BOARD]
            self.assertIn("--no-network", called.call_args.args[0])
            self.assertEqual((out / ".parts-cache.json").read_bytes(), RAW)
            reports.append((bundle / "evidence" / "bom_resolution.json").read_bytes())
            summaries.append((bundle / "evidence" / "summary.json").read_bytes())
        self.assertEqual(reports[0], reports[1])
        self.assertEqual(summaries[0], summaries[1])
        original = json.loads(summaries[0])
        self.assertEqual(original["lcsc_snapshot_sha256"], self.digest)
        items = json.loads(reports[0])["items"]
        self.assertEqual([i["status"] for i in items], ["found", "not_found", "malformed"])
        self.assertEqual(items[0]["lcsc_stock"], 73)
        self.assertEqual(self.catalog.read_bytes(), RAW)

        self.catalog.write_bytes(RAW.replace(b"73", b"74"))
        changed = self.grade(self.root / "different-stock")[BOARD]
        summary = json.loads((changed / "evidence" / "summary.json").read_bytes())
        self.assertEqual(summary["gates"], original["gates"])
        self.assertNotEqual(summary["lcsc_snapshot_sha256"], self.digest)

    def test_unset_keeps_the_local_live_lookup_mode(self):
        out = self.root / "live"
        out.mkdir()
        (out / ".parts-cache.json").write_bytes(RAW)  # Ordinary cache hits keep this test offline.
        with patch.dict(os.environ), patch.object(subprocess, "run", wraps=subprocess.run) as called:
            del os.environ[ENV]
            bundle = self.grade(out)[BOARD]
        self.assertNotIn("--no-network", called.call_args.args[0])
        self.assertNotIn(
            "lcsc_snapshot_sha256", json.loads((bundle / "evidence" / "summary.json").read_bytes())
        )

    def test_docker_is_offline_and_an_older_image_may_reformat_its_cache(self):
        out = self.root / "docker"

        def docker(cmd, **kwargs):
            if cmd[1] == "run":
                self.assertEqual(cmd[cmd.index("--network") + 1], "none")
                self.assertIn("--no-network", cmd[-1].split())
                self.assertNotIn(str(self.catalog), " ".join(cmd))
                (mounted,) = [arg for arg in cmd if arg.endswith(":/out/.parts-cache.json")]
                cache = Path(mounted.removesuffix(":/out/.parts-cache.json"))
                self.assertEqual(cache.read_bytes(), self.catalog.read_bytes())
                self.assertNotEqual(cache, out / ".parts-cache.json")
                cache.write_text(json.dumps(json.loads(self.catalog.read_bytes()), indent=2))
                ev = out / BOARD / "evidence"
                ev.mkdir(parents=True, exist_ok=True)
                (ev / "summary.json").write_text("{}")
                (ev / "bom_resolution.json").write_text(
                    json.dumps({"items": [{"lcsc": "C123", "status": "found", "lcsc_stock": stock}]})
                )
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        with patch("shutil.which", return_value="/usr/bin/docker"), patch("subprocess.run", side_effect=docker):
            stock = 73
            self.grade(out, local=False)
            self.assertEqual((out / ".parts-cache.json").read_bytes(), RAW)
            stock = 74
            with self.assertRaisesRegex(SystemExit, "differs.*C123"):
                self.grade(out, local=False)
            self.catalog.write_bytes(b'{"C123":{"status":"found"}}')
            with self.assertRaisesRegex(SystemExit, "differs.*C123"):
                self.grade(out, local=False)

    def test_missing_or_malformed_snapshot_and_missing_part(self):
        with patch.dict(os.environ, {"PCBA_BENCH_LCSC_SHA256": self.digest}):
            self.assertEqual(flow.frozen_catalog().sha256, self.digest)
            self.catalog.write_bytes(RAW + b" ")
            with self.assertRaisesRegex(SystemExit, "does not match"):
                flow.frozen_catalog()
            del os.environ[ENV]
            with self.assertRaisesRegex(SystemExit, "requires"):
                flow.frozen_catalog()
        self.catalog.unlink()
        with self.assertRaisesRegex(SystemExit, "Cannot read") as fail:
            self.grade(self.root / "out")
        self.assertNotIn(str(self.catalog), str(fail.exception))
        for data in [
            b"{",
            b"[]",
            b'{"bad":{"status":"found"}}',
            b'{"C123":[]}',
            b'{"C123":{"status":"not_checked"}}',
            b'{"C123":{"status":"found","refs":["R3"]}}',
        ]:
            with self.subTest(data=data):
                self.catalog.write_bytes(data)
                with self.assertRaises(SystemExit):
                    self.grade(self.root / "out")
        self.catalog.write_bytes(b'{"C123":{"status":"found"}}')
        with self.assertRaisesRegex(SystemExit, "no response for C456"):
            self.grade(self.root / "out")

    def test_prepare_and_finalize_enforce_panel_catalog_identity(self):
        # Invoke the unmodified entry points in a fresh private repository.
        shutil.copytree(HERE, self.repo / "judging", ignore=shutil.ignore_patterns("__pycache__", "out"))
        shutil.copytree(HERE.parent / "boards" / BOARD, self.repo / "boards" / BOARD)
        for name in ("prompts/judge.md", "RUBRIC.md", "results/render", "results/ranking.py"):
            dest = self.repo / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(HERE.parent / name, dest)

        def cmd(*args, check=True):
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            env.update(GIT_CONFIG_GLOBAL=str(self.root / "gitconfig"), GIT_CONFIG_NOSYSTEM="1")
            return subprocess.run(args, cwd=self.repo, env=env, text=True, capture_output=True, check=check)

        cmd("git", "init", "-q")
        cmd("git", "config", "user.name", "Fixture")
        cmd("git", "config", "user.email", "fixture@example.invalid")
        prepare = [sys.executable, "judging/prepare", RID, "--judge", "openai", "--local"]
        finalize = [sys.executable, "judging/finalize", RID, "--local", "--no-pr"]
        cmd(*prepare)
        (meta_file,) = (self.root / "seats").glob("*/meta.json")
        meta = json.loads(meta_file.read_bytes())
        self.assertEqual(meta["lcsc_snapshot_sha256"], self.digest)
        self.assertNotIn(str(self.catalog), meta_file.read_text())
        previous_seat = self.sub / "judgements" / "openai"
        previous_seat.mkdir(parents=True)
        (previous_seat / "meta.json").write_text(json.dumps(meta))
        self.catalog.write_bytes(RAW + b" ")
        next_seat = ["anthropic" if arg == "openai" else arg for arg in prepare]
        self.assertIn("LCSC snapshot differs", cmd(*next_seat, check=False).stderr)
        self.assertEqual(list((self.root / "seats").glob("*/meta.json")), [meta_file])
        self.catalog.write_bytes(RAW)
        reqs = tomllib.loads((self.repo / "boards" / BOARD / "requirements.toml").read_text())["requirement"]
        review = {
            "requirements": [{"id": r["id"], "verdict": "unmet", "reason": "fixture"} for r in reqs],
            "criteria": {c: {"score": 0, "reason": "fixture"} for c in "ABCDEF"},
            "caps_applied": [],
            "false_claims": [],
        }
        for seat in flow.panel()["judge"]:
            dest = self.sub / "judgements" / seat["vendor"]
            dest.mkdir(parents=True, exist_ok=True)
            (dest / "meta.json").write_text(json.dumps({**meta, **seat}))
            (dest / (BOARD + ".json")).write_text(json.dumps(review))
        last_seat = dest / "meta.json"
        previous = json.loads(last_seat.read_bytes())
        last_seat.write_text(json.dumps({k: v for k, v in previous.items() if k != "lcsc_snapshot_sha256"}))
        self.assertIn("LCSC snapshot differs", cmd(*finalize, check=False).stderr)
        last_seat.write_text(json.dumps(previous))
        self.catalog.write_bytes(RAW + b" ")
        self.assertIn("LCSC snapshot differs", cmd(*finalize, check=False).stderr)
        with patch.dict(os.environ):
            del os.environ[ENV]
            self.assertIn("LCSC snapshot differs", cmd(*finalize, check=False).stderr)
        self.assertFalse((self.sub / "score.json").exists())
        self.catalog.write_bytes(RAW)
        cmd(*finalize)
        score = (self.sub / "score.json").read_text()
        self.assertEqual(json.loads(score)["lcsc_snapshot_sha256"], self.digest)
        self.assertNotIn(str(self.catalog), score)


if __name__ == "__main__":
    unittest.main()
