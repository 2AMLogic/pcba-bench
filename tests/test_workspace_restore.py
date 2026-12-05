"""Exercise workspace restoration through the operator commands in a scratch repository."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
BOARDS = ("01-voltage-divider", "00-simple-led")


def contents(root):
    return {p.relative_to(root): p.read_bytes() if p.is_file() else None for p in root.rglob("*")}


class WorkspaceRestoreTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.output = self.root / "restored runs"
        config = self.root / "gitconfig"
        config.write_text("[user]\n name = Test\n email = test@example.invalid\n[core]\n autocrlf = input\n")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=str(config), GIT_CONFIG_NOSYSTEM="1")
        for name in ("bench", "boards", "prompts"):
            shutil.copytree(REPO / name, self.repo / name, ignore=shutil.ignore_patterns("__pycache__"))
        for name in (".gitattributes", ".gitignore"):
            shutil.copy2(REPO / name, self.repo / name)
        self.cmd("git", "init", "-q", "-b", "main")
        self.cmd("git", "add", ".")
        self.cmd("git", "commit", "-qm", "Benchmark inputs")

    def cmd(self, *args, check=True):
        return subprocess.run(args, cwd=self.repo, env=self.env, capture_output=True, text=True, check=check)

    def prepare(self, track="bare", tools="prompts/tools/bare.md"):
        runs = self.root / "prepared"
        self.cmd("bench/start", "--track", track, "--agent", "test / model", "--tools", tools,
                 "--runs-dir", runs, "--boards", *BOARDS, "--ceiling-minutes", "90", "--branch", "trial")
        self.source, = runs.iterdir()
        self.rid = self.source.name
        self.record = Path("submissions") / self.rid

    def restore(self, *args, check=True):
        return self.cmd("bench/restore", self.rid, "--runs-dir", self.output, *args, check=check)

    def drop_archived_supplement(self):
        self.cmd("git", "rm", self.record / "tools.md")
        self.cmd("git", "commit", "-qm", "Legacy preparation record")

    def test_custom_supplement_survives_fresh_clone_and_submission(self):
        tools = self.root / "private.md"
        tools.write_bytes(b"<!-- setup notes -->\r\n## Custom tools\r\n\r\nPython 3.\r\n")
        self.prepare("custom", tools)
        tools.unlink()
        self.cmd("git", "switch", "main")
        (self.repo / "prompts/initial.md").write_text("A newer prompt\n")
        self.cmd("git", "commit", "-qam", "Update prompt on main")
        fresh = self.root / "fresh"
        self.cmd("git", "clone", "-q", "--no-local", self.repo, fresh)
        self.repo = fresh

        self.restore("--ref", "origin/trial")
        ws = self.output / self.rid
        self.assertEqual(contents(self.source), contents(ws))
        prompt = (ws / "PROMPT.md").read_text()
        self.assertIn("cut off after 1.5 hours", prompt)
        self.assertNotIn("{", prompt.split("## Custom tools")[0])
        self.assertIn(f"- `{BOARDS[0]}`\n- `{BOARDS[1]}`", prompt)
        self.assertTrue(prompt.endswith("## Custom tools\n\nPython 3.\n"))
        self.assertIsNone(json.loads((ws / ".run.json").read_bytes())["started_at"])
        self.assertEqual(self.cmd("git", "branch", "--show-current").stdout.strip(), "main")
        self.assertEqual(self.cmd("git", "status", "--porcelain").stdout, "")

        self.cmd("git", "switch", "trial")
        self.cmd("bench/finish", self.rid, "--runs-dir", self.output, "--mark-start")
        (ws / "deliverables" / BOARDS[0] / "board.kicad_sch").write_text("(kicad_sch)\n")
        transcript = self.root / "session.jsonl"
        transcript.write_text("{}\n")
        self.cmd("bench/finish", self.rid, "--runs-dir", self.output, "--transcript", transcript, "--continues", "0")
        submitted = json.loads((self.repo / self.record / "run.json").read_bytes())
        self.assertEqual(submitted["attempted"], [BOARDS[0]])
        self.assertEqual((self.repo / self.record / "tools.md").read_bytes(), (ws / ".tools.md").read_bytes())
        self.output = self.root / "another-host"
        result = self.restore(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already started", result.stderr)
        self.assertFalse((self.output / self.rid).exists())

    def test_legacy_reference_supplement(self):
        self.prepare()
        self.drop_archived_supplement()
        self.cmd("bench/instructions", self.rid, "--runs-dir", self.output)
        instructions = (self.repo / self.record / "TEST_INSTRUCTIONS.md").read_text()
        restore_line = next(line for line in instructions.splitlines() if f"bench/restore {self.rid}" in line)
        self.cmd("sh", "-c", restore_line)
        self.assertEqual(contents(self.source), contents(self.output / self.rid))

    def test_legacy_custom_supplement(self):
        tools = self.root / "private.md"
        tools.write_text("Custom supplement\n")
        self.prepare("custom", tools)
        self.drop_archived_supplement()
        result = self.restore(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--tools FILE", result.stderr)
        self.restore("--tools", tools)
        self.assertEqual(contents(self.source), contents(self.output / self.rid))

    def test_hash_mismatches_leave_destination_available_for_retry(self):
        self.prepare()
        original = self.cmd("git", "rev-parse", "HEAD").stdout.strip()
        for path in (Path("boards") / BOARDS[0] / "BRIEF.md", Path("prompts/continue.md"), self.record / "tools.md"):
            (self.repo / path).write_text("Changed after preparation\n")
        self.cmd("git", "commit", "-qam", "Change recorded inputs")
        result = self.restore(check=False)
        self.assertNotEqual(result.returncode, 0)
        for key in ("inputs_sha256", "continue_prompt_sha256", "initial_prompt_sha256", "tools_sha256"):
            self.assertIn(key, result.stderr)
        self.assertEqual(list(self.output.iterdir()), [])
        self.restore("--ref", original)
        self.assertEqual(contents(self.source), contents(self.output / self.rid))

    def test_existing_work_is_preserved(self):
        self.prepare()
        self.output = self.source.parent
        (self.source / "deliverables" / BOARDS[0] / "DECISIONS.md").write_text("In progress\n")
        before = contents(self.source)
        result = self.restore(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already exists", result.stderr)
        self.assertEqual(contents(self.source), before)


if __name__ == "__main__":
    unittest.main()
