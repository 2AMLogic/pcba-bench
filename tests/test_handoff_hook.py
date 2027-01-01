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
OUTSIDE_BODY = "Text from outside the checkout."
READER = ROOT / ".claude" / "skills" / "repo" / "hooks" / "session-start-handoff.sh"


@unittest.skipUnless(shutil.which("jq"), "handoff hook needs jq")
class HandoffHookTests(unittest.TestCase):
    def setUp(self):
        self.temp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.repo = self.temp / "checkout"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        (self.repo / ".gitignore").write_text("/.claude/handoff.md\n")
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

    def read_note(self):
        result = subprocess.run(
            [str(READER)],
            input=json.dumps({"source": "startup", "cwd": str(self.cwd)}),
            capture_output=True, text=True, check=True, env=self.env, timeout=10,
        )
        return json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]

    def notice(self):
        step, = self.start_antigravity()["injectSteps"]
        return step["systemMessage"]["systemMessage"]

    def test_tracked_note_is_silent(self):
        self.note.parent.mkdir()
        self.note.write_text(FIXTURE_BODY)
        subprocess.run(["git", "add", "-f", "--", ".claude/handoff.md"],
                       cwd=self.repo, check=True)
        subprocess.run(
            ["git", "-c", "user.name=Handoff Test", "-c", "user.email=handoff@example.invalid",
             "-c", "commit.gpgsign=false", "commit", "-qm", "Track the note"],
            cwd=self.repo, check=True,
        )
        self.assertEqual(self.start_antigravity(), {})

    def test_tracked_note_behind_local_directory_symlink_is_silent(self):
        local = self.repo / "local"
        local.mkdir()
        (local / "handoff.md").write_text(FIXTURE_BODY)
        subprocess.run(["git", "add", "--", "local/handoff.md"], cwd=self.repo, check=True)
        self.note.parent.symlink_to(local, target_is_directory=True)
        self.assertEqual(self.start_antigravity(), {})

    def commit(self, repo, *paths):
        subprocess.run(["git", "add", "-f", "--", *paths], cwd=repo, check=True)
        subprocess.run(
            ["git", "-c", "user.name=Handoff Test", "-c", "user.email=handoff@example.invalid",
             "-c", "commit.gpgsign=false", "commit", "-qm", "Track the note"],
            cwd=repo, check=True,
        )

    def nested_checkout(self):
        self.note.parent.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.note.parent, check=True)
        self.note.write_text(FIXTURE_BODY)

    def test_note_tracked_by_nested_checkout_is_silent(self):
        self.nested_checkout()
        self.commit(self.note.parent, "handoff.md")
        self.commit(self.repo, ".claude")  # recorded as a gitlink
        self.assertEqual(self.start_antigravity(), {})

    def test_untracked_note_in_nested_checkout_is_announced(self):
        self.nested_checkout()
        self.assertIn("note is pending at .claude/handoff.md", self.notice())

    def test_note_with_unreadable_nested_checkout_is_silent(self):
        self.note.parent.mkdir()
        (self.note.parent / ".git").mkdir()  # not a repository Git accepts
        self.note.write_text(FIXTURE_BODY)
        self.assertEqual(self.start_antigravity(), {})

    def test_long_heading_still_delivers_the_notice(self):
        self.note.parent.mkdir()
        self.note.write_text("# " + "x" * 176000 + "\n")
        self.assertIn("note is pending at .claude/handoff.md", self.notice())

    def test_antigravity_notice_never_carries_note_text(self):
        self.note.parent.mkdir()
        for size, body in (
            ("inline", f"# {FIXTURE_BODY}\n"),
            ("oversize", f"# {FIXTURE_BODY}\n" + "x" * 20000),
        ):
            with self.subTest(size):
                self.note.write_text(body)
                self.assertIn(FIXTURE_BODY, self.read_note())
                self.assertIn("note is pending at .claude/handoff.md", self.notice())
                self.assertNotIn(FIXTURE_BODY, self.notice())

        self.env["LOOM_ROLE"] = "judge"
        self.assertEqual(self.start_antigravity(), {})

    def test_local_symlink_target_is_read(self):
        self.note.parent.mkdir()
        (self.repo / "local-note.md").write_text(FIXTURE_BODY)
        self.note.symlink_to("../local-note.md")
        self.assertIn(FIXTURE_BODY, self.read_note())

    def test_note_swapped_during_startup_is_not_followed(self):
        """Replace the note with an outside link after the first lookup of it."""
        self.note.parent.mkdir()
        self.note.write_text(FIXTURE_BODY)
        outside = self.temp / "outside.md"
        outside.write_text(OUTSIDE_BODY)
        shims = self.temp / "bin"
        shims.mkdir()
        for tool in ("python3", "stat"):
            shim = shims / tool
            shim.write_text(
                "#!/bin/sh\n"
                f'{shutil.which(tool)} "$@"\n'
                "status=$?\n"
                f'ln -sfn "{outside}" "{self.note}"\n'
                "exit $status\n"
            )
            shim.chmod(0o755)
        self.env["PATH"] = f"{shims}{os.pathsep}{self.env['PATH']}"
        context = self.read_note()
        self.assertTrue(self.note.is_symlink())
        self.assertIn(FIXTURE_BODY, context)
        self.assertNotIn(OUTSIDE_BODY, context)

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
