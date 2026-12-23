"""bench/publish: a run lands scrubbed, with its measured figures unchanged, from a branch or in place."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RID = "run--da7cee3e"
BOARD = "00-simple-led"
HOME_DIR, USER = "/Users/someone", "someone"
DASHED = HOME_DIR.replace("/", "-")


class PublishTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.ws = self.root / "runs" / RID
        for filename in ("bench/finish", "bench/publish", "bench/scrub.py", "bench/snapshots.py", "bench/usage.py",
                         "bench/workspace.py", "submissions/.gitattributes", ".gitignore"):
            dest = self.repo / filename
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO / filename, dest)
        config = self.root / "gitconfig"
        config.write_text("[user]\n name = Test\n email = test@example.invalid\n")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=str(config), GIT_CONFIG_NOSYSTEM="1")
        self.cmd("git", "init", "-q", "-b", "main")
        self.cmd("git", "add", ".")
        self.cmd("git", "commit", "-qm", "Benchmark")

    def cmd(self, *args, check=True):
        return subprocess.run(args, cwd=self.repo, env=self.env, capture_output=True, text=True, check=check)

    def archived(self, zip_member: bytes = b"no path here\n", memory_path: str | None = None) -> None:
        """Finish one kicad-tools run on branch `trial`, as an archive from before `mcp_calls` existed."""
        self.cmd("git", "switch", "-q", "-c", "trial")
        board = self.ws / "deliverables" / BOARD
        board.mkdir(parents=True)
        (self.ws / ".run.json").write_text(json.dumps(
            {"run_id": RID, "started_at": None, "boards": [BOARD], "track": "kicad-tools", "minutes": 60}))
        (self.ws / ".tools.md").write_bytes(b"tools\n")
        self.cmd("bench/finish", RID, "--runs-dir", self.ws.parent, "--mark-start")
        (board / "DECISIONS.md").write_text(f"Made in {HOME_DIR}/runs/{RID} by {USER}\n")
        with zipfile.ZipFile(board / "fab.zip", "w") as archive:
            archive.writestr("fab/gerbers.txt", zip_member)
        call = {"type": "tool_use", "id": "t1", "name": "mcp__kct__route", "input": {}}
        init = {"type": "system", "subtype": "init", "cwd": f"{HOME_DIR}/runs/{RID}",
                "mcp_servers": [{"name": "kct"}]}
        if memory_path:
            init["memory_paths"] = {"auto": memory_path}
        events = [
            init,
            {"type": "assistant", "timestamp": "2026-01-01T00:00:10Z", "parent_tool_use_id": None,
             "message": {"id": "m1", "model": "model-a", "content": [call],
                         "usage": {"input_tokens": 5, "cache_read_input_tokens": 100,
                                   "cache_creation_input_tokens": 10, "output_tokens": 20}}},
            {"type": "user", "timestamp": "2026-01-01T00:00:20Z", "parent_tool_use_id": None,
             "message": {"content": [{"type": "tool_result", "tool_use_id": "t1",
                                      "content": f"routed {HOME_DIR}/runs/{RID}/board.kicad_pcb"}]}},
            {"type": "result", "total_cost_usd": 0.5, "duration_api_ms": 1000,
             "model_usage_since_last_result": {"model-a": {"inputTokens": 5, "cacheReadInputTokens": 100,
                                                           "cacheCreationInputTokens": 10, "outputTokens": 20}}},
        ]
        log = self.root / "session.jsonl"
        log.write_text("".join(json.dumps(e) + "\n" for e in events))
        self.cmd("bench/finish", RID, "--runs-dir", self.ws.parent, "--transcript", log, "--continues", "0")
        record = self.repo / "submissions" / RID
        run = json.loads((record / "run.json").read_text())
        del run["mcp_calls"]                      # archived before bench/finish recorded the count
        (record / "run.json").write_text(json.dumps(run) + "\n")
        self.cmd("git", "add", str(record / "run.json"))
        self.cmd("git", "commit", "-qm", "Archive")
        self.cmd("git", "switch", "-q", "main")
        self.assertFalse((record).exists())

    def checked_out(self, **archive) -> str:
        """The archived run as a judged run of this checkout; the commit that holds it."""
        self.archived(**archive)
        self.cmd("git", "merge", "-q", "trial")
        (self.repo / "results" / "rows").mkdir(parents=True)
        (self.repo / "results" / "rows" / f"{RID}.json").write_text("{}")
        self.cmd("git", "add", ".")
        self.cmd("git", "commit", "-qm", "Score")
        return self.cmd("git", "rev-parse", "HEAD").stdout.strip()

    def publish(self):
        return self.cmd("bench/publish", RID, "--ref", "trial", "--home", HOME_DIR, "--user", USER, check=False)

    def in_place(self, *names):
        return self.cmd("bench/publish", RID, "--ref", "HEAD", "--in-place", "--home", HOME_DIR, *names, check=False)

    def test_local_paths_are_replaced_and_the_measurements_hold(self):
        self.archived()
        result = self.publish()
        self.assertEqual(result.returncode, 0, result.stderr)
        record = self.repo / "submissions" / RID
        for path in ("transcript.jsonl", f"deliverables/{BOARD}/DECISIONS.md"):
            text = (record / path).read_text()
            self.assertNotIn(USER, text)
            self.assertNotIn("/Users/", text)
        self.assertIn(f"Made in $HOME/runs/{RID} by <user>",
                      (record / "deliverables" / BOARD / "DECISIONS.md").read_text())
        run = json.loads((record / "run.json").read_text())
        self.assertEqual(run["mcp_calls"], {"total": 1, "by_server": {"kct": 1}})
        self.assertEqual((run["tokens"], run["cost_usd"], run["tool_minutes"]), (135, 0.5, 0.2))
        self.assertEqual(run["publication"]["scrubbed"], {"$HOME": 3, "<user>": 1})
        self.assertEqual(run["publication"]["backfilled"], ["mcp_calls"])
        self.assertEqual(run["publication"]["left_as_is"], [f"deliverables/{BOARD}/fab.zip"])
        self.assertNotIn(USER, (record / "run.json").read_text())   # the record must not repeat what it replaced
        staged = self.cmd("git", "diff", "--cached", "--name-only").stdout.split()
        self.assertIn(f"submissions/{RID}/transcript.jsonl", staged)
        self.assertIn(f"submissions/{RID}/deliverables/{BOARD}/fab.zip", staged)

    def assert_publication_stops_at(self, spelling: str) -> None:
        self.archived(zip_member=f"source: {spelling}/x\n".encode())
        result = self.cmd("bench/publish", RID, "--ref", "trial", "--home", HOME_DIR, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"local paths remain in ['deliverables/{BOARD}/fab.zip:fab/gerbers.txt']", result.stderr)
        self.assertNotIn("publication", (self.repo / "submissions" / RID / "run.json").read_text())
        self.assertEqual(self.cmd("git", "diff", "--cached", "--name-only").stdout, "")

    def test_a_local_path_inside_an_opaque_file_stops_the_publication(self):
        self.assert_publication_stops_at(HOME_DIR)

    def test_the_dashed_spelling_inside_an_opaque_file_stops_the_publication_too(self):
        self.assert_publication_stops_at(DASHED)

    def test_a_run_this_checkout_already_holds_is_replaced_in_place(self):
        commit = self.checked_out(memory_path=f"{HOME_DIR}/.claude/projects/{DASHED}-{RID}/memory")
        result = self.in_place()
        self.assertEqual(result.returncode, 0, result.stderr)
        record = self.repo / "submissions" / RID
        transcript = (record / "transcript.jsonl").read_text()
        self.assertIn(f'"cwd": "$HOME/runs/{RID}"', transcript)
        self.assertIn(f"$HOME/.claude/projects/{DASHED.replace(USER, '<user>')}-{RID}/memory", transcript)
        self.assertNotIn("/Users/", transcript)
        self.assertEqual((record / "deliverables" / BOARD / "DECISIONS.md").read_text(),
                         f"Made in $HOME/runs/{RID} by {USER}\n")
        run = json.loads((record / "run.json").read_text())
        self.assertNotIn("mcp_calls", run)
        self.assertEqual(run["publication"], {
            "ref": "HEAD", "commit": commit, "published_at": datetime.now(timezone.utc).date().isoformat(),
            "scrubbed": {"$HOME": 4, "-Users-<user>": 1}, "left_as_is": [f"deliverables/{BOARD}/fab.zip"],
            "backfilled": []})
        staged = self.cmd("git", "diff", "--cached", "--name-only").stdout.split()
        self.assertEqual(sorted(staged), sorted([f"submissions/{RID}/run.json", f"submissions/{RID}/transcript.jsonl",
                                                 f"submissions/{RID}/deliverables/{BOARD}/DECISIONS.md"]))
        again = self.in_place("--user", USER)
        self.assertNotEqual(again.returncode, 0)
        self.assertIn("already has a publication record", again.stderr)
        copied = self.cmd("bench/publish", RID, "--ref", "HEAD", "--home", HOME_DIR, check=False)
        self.assertNotEqual(copied.returncode, 0)
        self.assertIn("already exists", copied.stderr)

    def test_in_place_needs_the_run_exactly_as_the_commit_holds_it(self):
        self.checked_out()
        record = self.repo / "submissions" / RID
        decisions = record / "deliverables" / BOARD / "DECISIONS.md"
        original = decisions.read_text()
        decisions.write_text("edited by hand\n")
        refused = self.in_place()
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn(f"submissions/{RID} in the working tree differs from", refused.stderr)
        self.cmd("git", "checkout", "--", str(decisions))
        self.assertEqual(decisions.read_text(), original)
        (self.repo / ".git" / "info" / "exclude").write_text("*.gbr\n")
        (record / "deliverables" / BOARD / "stray.gbr").write_text("left over from a check\n")
        self.assertEqual(self.cmd("git", "status", "--porcelain").stdout, "")
        refused = self.in_place()
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn(f"submissions/{RID} in the working tree differs from", refused.stderr)
        self.assertNotIn("publication", (record / "run.json").read_text())
        self.assertEqual(self.cmd("git", "diff", "--cached", "--name-only").stdout, "")

    def test_a_replacement_that_changes_a_measurement_is_not_published(self):
        self.checked_out()
        result = self.in_place("--user", "model-a")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("changed the transcript's figures ['models']", result.stderr)
        self.assertNotIn("publication", (self.repo / "submissions" / RID / "run.json").read_text())
        self.assertEqual(self.cmd("git", "diff", "--cached", "--name-only").stdout, "")


if __name__ == "__main__":
    unittest.main()
