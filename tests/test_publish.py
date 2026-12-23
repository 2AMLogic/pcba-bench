"""bench/publish: an unjudged run from a branch lands scrubbed, with its measured figures unchanged."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RID = "run--da7cee3e"
BOARD = "00-simple-led"
HOME_DIR, USER = "/Users/someone", "someone"


class PublishTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.ws = self.root / "runs" / RID
        for filename in ("bench/finish", "bench/publish", "bench/snapshots.py", "bench/usage.py",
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

    def archived(self, zip_member: bytes = b"no path here\n") -> None:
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
        events = [
            {"type": "system", "subtype": "init", "cwd": f"{HOME_DIR}/runs/{RID}", "mcp_servers": [{"name": "kct"}]},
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

    def publish(self):
        return self.cmd("bench/publish", RID, "--ref", "trial", "--home", HOME_DIR, "--user", USER, check=False)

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

    def test_a_local_path_inside_an_opaque_file_stops_the_publication(self):
        self.archived(zip_member=f"source: {HOME_DIR}/x\n".encode())
        result = self.publish()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"local paths remain in ['deliverables/{BOARD}/fab.zip:fab/gerbers.txt']", result.stderr)
        self.assertNotIn("publication", (self.repo / "submissions" / RID / "run.json").read_text())
        self.assertEqual(self.cmd("git", "diff", "--cached", "--name-only").stdout, "")


if __name__ == "__main__":
    unittest.main()
