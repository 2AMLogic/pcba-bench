"""The /repo:handoff preflight stops unless the session note is gitignored."""

import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class HandoffNoteIgnored(unittest.TestCase):
    @unittest.skipUnless((ROOT / ".git").exists(), "not a git checkout")
    def test_root_gitignore_covers_handoff_note(self):
        # -v names the matching file, so a machine-local exclude cannot pass.
        found = subprocess.run(
            ["git", "check-ignore", "-v", ".claude/handoff.md"],
            cwd=ROOT, capture_output=True, text=True,
        )
        self.assertTrue(found.stdout.startswith(".gitignore:"), found.stdout)


if __name__ == "__main__":
    unittest.main()
