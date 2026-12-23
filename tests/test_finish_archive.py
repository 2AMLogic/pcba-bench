"""Exercise the bytes actually committed by bench/finish in a scratch operator repository."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zipfile


REPO = Path(__file__).resolve().parents[1]
RID = "run--12345678"
BOARD = "00-simple-led"
RECORD = Path("submissions") / RID
HOME_DIR, USER = "/Users/someone", "someone"


class FinishArchiveTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.ws = self.root / "runs" / RID
        self.board = self.ws / "deliverables" / BOARD
        self.board.mkdir(parents=True)
        for filename in ("bench/finish", "bench/scrub.py", "bench/snapshots.py", "bench/usage.py",
                         "bench/workspace.py", "submissions/.gitattributes", ".gitignore"):
            dest = self.repo / filename
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO / filename, dest)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=str(self.root / "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
                        XDG_CONFIG_HOME=str(self.root / "xdg"))
        self.cmd("git", "config", "--global", "user.name", "Fixture")
        self.cmd("git", "config", "--global", "user.email", "fixture@example.invalid")
        self.cmd("git", "config", "--global", "core.autocrlf", "input")
        exclusions = self.root / "operator ignores"
        exclusions.write_text("*.gbr\n*.jsonl\n")
        self.cmd("git", "config", "--global", "core.excludesFile", str(exclusions))
        with (self.repo / ".gitignore").open("a") as f:
            f.write("\n*.drl\n")
        self.cmd("git", "init", "-q", "-b", "run/trial")
        self.cmd("git", "add", ".")
        self.cmd("git", "commit", "-qm", "Benchmark")
        (self.ws / ".run.json").write_text(json.dumps(
            {"run_id": RID, "started_at": None, "minutes": 60, "boards": [BOARD], "track": "bare"}))
        (self.ws / ".tools.md").write_bytes(b"Native tools\r\n")
        self.cmd("bench/finish", RID, "--runs-dir", self.ws.parent, "--mark-start")

    def cmd(self, *args):
        return subprocess.run(args, cwd=self.repo, env=self.env, check=True, capture_output=True).stdout

    def finish(self, log) -> str:
        return self.cmd("bench/finish", RID, "--runs-dir", self.ws.parent, "--transcript", log,
                        "--continues", "0").decode()

    def blob(self, path):
        return self.cmd("git", "cat-file", "blob", f"judge/{RID}:{(RECORD / path).as_posix()}")

    def test_commits_fabrication_and_transcript_bytes(self):
        files = {
            "board.kicad_pcb": b"(kicad_pcb)\n",
            "fab/bom.csv": b"ref,value\r\nR1,10k\r\n",
            "fab/copper.gbr": b"G04 top layer*\r\nM02*\r\n",
            "fab/drills.drl": b"M48\r\nM30\n",
            "lib/package.bin": b"\0\xff\r\n",
        }
        for name, data in files.items():
            path = self.board / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        log = self.root / "session.jsonl"
        log.write_bytes(b'{"event":"begin"}\r\n{"event":"end"}\r\n')
        self.finish(log)
        expected = {Path("deliverables") / BOARD / name: data for name, data in files.items()}
        expected[Path("transcript.jsonl")] = log.read_bytes()
        expected[Path("tools.md")] = (self.ws / ".tools.md").read_bytes()
        fresh = self.root / "judge"
        self.cmd("git", "-c", "core.autocrlf=true", "clone", "-q", "--branch", f"judge/{RID}", self.repo, fresh)
        for path, data in expected.items():
            with self.subTest(path=path):
                self.assertEqual(self.blob(path), data)
                self.assertEqual((fresh / RECORD / path).read_bytes(), data)
        self.assertEqual(json.loads(self.blob("run.json"))["attempted"], [BOARD])

    def test_empty_submission_keeps_unrelated_changes_out_of_its_commit(self):
        staged = self.repo / "operator-notes.md"
        staged.write_bytes(b"Local notes\r\n")
        self.cmd("git", "add", staged)
        notes = self.repo / RECORD / "review-notes.md"
        notes.parent.mkdir(parents=True)
        notes.write_bytes(b"Untracked operator notes\n")
        log = self.root / "session"
        log.write_bytes(b"Finished\r\n")
        self.finish(log)
        self.assertEqual(json.loads(self.blob("run.json"))["attempted"], [])
        self.assertEqual(self.blob("transcript"), log.read_bytes())
        committed = self.cmd("git", "ls-tree", "-r", "--name-only", "HEAD").splitlines()
        self.assertNotIn(b"operator-notes.md", committed)
        self.assertNotIn(os.fsencode(notes.relative_to(self.repo).as_posix()), committed)
        self.assertEqual(self.cmd("git", "diff", "--cached", "--name-only").splitlines(), [b"operator-notes.md"])
        # Unrelated text still uses the operator's CRLF policy.
        self.assertEqual(self.cmd("git", "cat-file", "blob", ":operator-notes.md"), b"Local notes\n")

    def test_a_home_directory_is_flagged_and_committed_as_it_is(self):
        self.env["HOME"] = HOME_DIR
        netlist = self.board / "board.kicad_net"
        netlist.write_text(f'(source "{HOME_DIR}/runs/{RID}/board.kicad_sch")\n')
        with zipfile.ZipFile(self.board / "fab.zip", "w") as archive:
            archive.writestr("fab/gerbers.txt", f"made in {HOME_DIR}\n")
        log = self.root / "session.jsonl"
        log.write_text(json.dumps({
            "type": "system", "subtype": "init", "cwd": f"{HOME_DIR}/runs/{RID}",
            "memory_paths": {"auto": f"{HOME_DIR}/.claude/projects/-Users-{USER}-{RID}/memory"}}) + "\n")
        out = self.finish(log)
        self.assertIn("home directory (CLAUDE.md rule 1)", out)
        for name in ("transcript.jsonl", f"deliverables/{BOARD}/board.kicad_net",
                     f"deliverables/{BOARD}/fab.zip:fab/gerbers.txt"):
            self.assertIn(name, out)
        self.assertIn(f"bench/publish {RID} --in-place --ref HEAD --home {HOME_DIR}", out)
        self.assertNotIn("protocol violations", out)
        self.assertEqual(self.blob("transcript.jsonl"), log.read_bytes())
        self.assertEqual(self.blob(f"deliverables/{BOARD}/board.kicad_net"), netlist.read_bytes())
        self.assertEqual(json.loads(self.blob("run.json"))["leak_scan"], {"hits": [], "clean": True})

    def test_no_home_directory_warning_without_a_home_directory(self):
        log = self.root / "session.jsonl"
        log.write_text('{"type":"system","subtype":"init","cwd":"/srv/runs/run--12345678"}\n')
        self.assertNotIn("home directory", self.finish(log))


if __name__ == "__main__":
    unittest.main()
