"""The registered startup hook only surfaces notes from the current checkout."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_BODY = "Pending work for this checkout."


@unittest.skipUnless(shutil.which("jq"), "handoff hook needs jq")
class HandoffHookTests(unittest.TestCase):
    def setUp(self):
        self.temp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.repo = self.temp / "checkout"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        self.cwd = self.repo / "subdir"
        self.cwd.mkdir()
        self.note = self.repo / ".claude" / "handoff.md"
        self.env = {
            **os.environ,
            "CLAUDE_PROJECT_DIR": "",
            "LOOM_ROLE": "",
            "REPO_HANDOFF_SIBLING_ROOT": "",
        }

    def start_antigravity(self):
        agents = ROOT / ".agents"
        hooks = json.loads((agents / "hooks.json").read_text())
        command, = hooks["repo-skills-handoff"]["SessionStart"]
        result = subprocess.run(
            [command["command"]],
            cwd=agents,
            input=json.dumps({"hookEventName": "SessionStart", "cwd": str(self.cwd)}),
            capture_output=True, text=True, check=True, env=self.env, timeout=10,
        )
        return json.loads(result.stdout)

    def test_regular_note_reaches_interactive_session(self):
        self.note.parent.mkdir()
        self.note.write_text(FIXTURE_BODY)
        message = self.start_antigravity()["injectSteps"][0]["systemMessage"]
        self.assertIn(FIXTURE_BODY, message["systemMessage"])

        self.env["LOOM_ROLE"] = "judge"
        self.assertEqual(self.start_antigravity(), {})

    def test_local_symlink_target_reaches_interactive_session(self):
        self.note.parent.mkdir()
        (self.repo / "local-note.md").write_text(FIXTURE_BODY)
        self.note.symlink_to("../local-note.md")
        message = self.start_antigravity()["injectSteps"][0]["systemMessage"]
        self.assertIn(FIXTURE_BODY, message["systemMessage"])

    def test_outside_note_symlink_is_silent(self):
        self.note.parent.mkdir()
        sibling = self.temp / "checkout-other"
        sibling.mkdir()
        outside_note = sibling / "handoff.md"
        outside_note.write_text(FIXTURE_BODY)
        self.note.symlink_to(outside_note)
        self.assertEqual(self.start_antigravity(), {})

    def test_outside_note_directory_is_silent(self):
        sibling = self.temp / "checkout-other"
        sibling.mkdir()
        (sibling / "handoff.md").write_text(FIXTURE_BODY)
        self.note.parent.symlink_to(sibling, target_is_directory=True)
        self.assertEqual(self.start_antigravity(), {})
