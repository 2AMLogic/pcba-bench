"""Checks run by /repo:handoff before handing off a session."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class HandoffNoteIgnored(unittest.TestCase):
    @unittest.skipUnless((ROOT / ".git").exists(), "not a git checkout")
    def test_root_gitignore_covers_handoff_note(self):
        note = ".claude/handoff.md"
        ignored = subprocess.run(["git", "check-ignore", "-q", note], cwd=ROOT)
        self.assertEqual(ignored.returncode, 0, f"{note} must be ignored")

        # -v names the matching file, so a machine-local exclude cannot pass.
        found = subprocess.run(
            ["git", "check-ignore", "-v", note],
            cwd=ROOT, capture_output=True, text=True,
        )
        self.assertTrue(found.stdout.startswith(".gitignore:"), found.stdout)


@unittest.skipUnless(shutil.which("jq") and (ROOT / ".git").exists(),
                     "handoff preflight needs jq and a git checkout")
class HandoffPreflight(unittest.TestCase):
    def test_hook_preflights_require_python(self):
        bash = shutil.which("bash")
        path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for tool in ("bash", "git", "jq"):
            (path / tool).symlink_to(shutil.which(tool))

        preflights = (
            (".agents/skills/repo/references/handoff-runtimes.md", "## Antigravity preflight"),
            (".claude/skills/repo/references/handoff-runtimes.md", "## Antigravity preflight"),
            (".agents/skills/repo-handoff/SKILL.md", "### 0. Preflight"),
            (".claude/commands/repo/handoff.md", "### 0. Preflight"),
        )
        for python_available in (False, True):
            if python_available:
                (path / "python3").symlink_to(sys.executable)
            for filename, heading in preflights:
                with self.subTest(filename=filename, python_available=python_available):
                    section = (ROOT / filename).read_text().split(heading, 1)[1]
                    check = section.split("```bash\n", 1)[1].split("\n```", 1)[0]
                    result = subprocess.run(
                        [bash, "-c", check], cwd=ROOT,
                        env={**os.environ, "BASH_ENV": "", "PATH": str(path)}, check=False,
                        capture_output=True, text=True, timeout=10,
                    )
                    if python_available:
                        self.assertEqual(result.returncode, 0, result.stderr)
                    else:
                        self.assertEqual(result.returncode, 1)
                        self.assertIn("python3", result.stderr)


@unittest.skipUnless(shutil.which("git") and shutil.which("bash"), "needs git and bash")
class HandoffDestinationCheck(unittest.TestCase):
    """Check 4, as published in both command copies, run in a scratch checkout."""

    COPIES = (".agents/skills/repo-handoff/SKILL.md", ".claude/commands/repo/handoff.md")

    def run_check(self, filename, repo):
        section = (ROOT / filename).read_text().split("\n# 4. Is the note safe", 1)[1]
        check = "# 4" + section.split("\n```", 1)[0]
        return subprocess.run(
            [shutil.which("bash"), "-c", check], cwd=repo, check=False,
            env={**os.environ, "BASH_ENV": ""},
            capture_output=True, text=True, timeout=10,
        )

    def test_tracked_destination_blocks_and_missing_rule_does_not(self):
        for filename in self.COPIES:
            for case in ("ignored", "unignored", "tracked", "nested", "symlink"):
                with self.subTest(filename=filename, case=case):
                    repo = Path(self.enterContext(tempfile.TemporaryDirectory()))
                    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
                    note = repo / ".claude" / "handoff.md"
                    note.parent.mkdir()
                    note.write_text("note")
                    if case != "unignored":
                        (repo / ".gitignore").write_text("/.claude/handoff.md\n")
                    if case == "tracked":
                        subprocess.run(["git", "add", "-f", str(note)], cwd=repo, check=True)
                    if case == "nested":
                        subprocess.run(["git", "init", "-q"], cwd=note.parent, check=True)
                        subprocess.run(["git", "add", "handoff.md"], cwd=note.parent, check=True)
                    if case == "symlink":
                        note.unlink()
                        note.symlink_to("../other.md")
                    result = self.run_check(filename, repo)
                    blocked = case in ("tracked", "nested", "symlink")
                    self.assertEqual("Do not write" in result.stderr, blocked, result.stderr)
                    self.assertEqual(result.returncode == 0, case == "ignored", result.stderr)


if __name__ == "__main__":
    unittest.main()
