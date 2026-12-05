"""Runs without a deadline: end reasons, measured usage, snapshot history and the results table."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "bench"))
import usage  # noqa: E402
import workspace  # noqa: E402

BOARDS = ("00-simple-led", "01-voltage-divider")


def claude_log(path, cut_off=False):
    """Two turns of a Claude Code stream-json session; the second optionally killed before its result."""
    def assistant(mid, stamp, content, out):
        return {"type": "assistant", "timestamp": stamp, "parent_tool_use_id": None,
                "message": {"id": mid, "model": "model-a", "content": content,
                            "usage": {"input_tokens": 5, "cache_read_input_tokens": 100,
                                      "cache_creation_input_tokens": 10, "output_tokens": out}}}

    def result(model_usage, cost):
        return {"type": "result", "total_cost_usd": cost, "duration_api_ms": 4000,
                "model_usage_since_last_result": model_usage}

    def tool_result(tid, stamp):
        return {"type": "user", "timestamp": stamp, "parent_tool_use_id": None,
                "message": {"content": [{"type": "tool_result", "tool_use_id": tid}]}}

    tool = lambda tid: [{"type": "tool_use", "id": tid, "name": "Bash", "input": {}}]  # noqa: E731
    events = [
        {"driver": "prompt", "t": 0, "text": "go"},
        # Two overlapping tool calls: 00:00:10-00:00:40 and 00:00:20-00:01:10 cover 60 s, not 80.
        assistant("m1", "2026-01-01T00:00:10Z", tool("t1"), 1),
        assistant("m2", "2026-01-01T00:00:20Z", tool("t2"), 1),
        tool_result("t1", "2026-01-01T00:00:40Z"),
        tool_result("t2", "2026-01-01T00:01:10Z"),
        result({"model-a": {"inputTokens": 10, "cacheReadInputTokens": 200, "cacheCreationInputTokens": 20,
                            "outputTokens": 300, "thinkingTokens": 120},
                "model-b": {"inputTokens": 1, "outputTokens": 2}}, 0.5),
        assistant("m3", "2026-01-01T00:02:00Z", [{"type": "text", "text": "more"}], 7),
    ]
    if not cut_off:
        events.append(result({"model-a": {"inputTokens": 5, "cacheReadInputTokens": 100,
                                          "cacheCreationInputTokens": 10, "outputTokens": 50}}, 0.75))
    path.write_text("".join(json.dumps(e) + "\n" for e in events))


class UsageTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.log = Path(temp.name) / "t.jsonl"

    def test_claude_totals_come_from_result_events(self):
        claude_log(self.log)
        m = usage.measure(self.log)
        self.assertEqual(m["models"]["model-a"], {"input": 15, "cache_read": 300, "cache_write": 30,
                                                  "output": 350, "reasoning": 120})
        self.assertEqual(m["models"]["model-b"]["output"], 2)
        self.assertEqual(m["tokens"]["total"], 15 + 300 + 30 + 350 + 1 + 2)
        self.assertEqual((m["cost_usd_reported"], m["turns"], m["complete"]), (0.75, 2, True))
        self.assertEqual(m["tool_seconds"], 60.0)

    def test_a_turn_killed_before_its_result_is_counted_and_marked(self):
        claude_log(self.log, cut_off=True)
        m = usage.measure(self.log)
        self.assertFalse(m["complete"])
        self.assertEqual(m["models"]["model-a"]["cache_read"], 200 + 100)
        self.assertEqual(m["models"]["model-a"]["output"], 300 + 7)

    def test_codex_cached_tokens_are_not_counted_twice(self):
        total = {"inputTokens": 1000, "cachedInputTokens": 900, "cacheWriteInputTokens": 0,
                 "outputTokens": 50, "reasoningOutputTokens": 20, "totalTokens": 1050}
        events = [
            {"method": "thread/tokenUsage/updated", "params": {"threadId": "a", "tokenUsage": {"total": {"inputTokens": 1}}}},
            {"method": "thread/tokenUsage/updated", "params": {"threadId": "a", "tokenUsage": {"total": total}}},
            {"method": "item/completed", "params": {"item": {"type": "commandExecution", "id": "x",
                                                             "startedAtMs": 1000, "completedAtMs": 4500}}},
            {"method": "turn/completed", "params": {"turn": {"status": "completed"}}},
        ]
        self.log.write_text("".join(json.dumps(e) + "\n" for e in events))
        m = usage.measure(self.log)
        self.assertEqual(m["tokens"], {"input": 100, "cache_read": 900, "cache_write": 0, "output": 50,
                                       "reasoning": 20, "total": 1050})
        self.assertEqual((m["tool_seconds"], m["complete"]), (3.5, True))

    def test_unknown_format_reports_nothing(self):
        self.log.write_text("plain text\n{}\n")
        m = usage.measure(self.log)
        self.assertEqual((m["source"], m["tokens"]), ("unknown", None))


class LegacyPromptTest(unittest.TestCase):
    def test_a_fixed_time_manifest_still_renders_its_allotment(self):
        with tempfile.TemporaryDirectory() as temp:
            files = {"prompts/initial.md": b"<!-- c -->\nYou have {MINUTES} minutes. {BOARD_LIST}\n---- TOOLS SUPPLEMENT\n",
                     "prompts/continue.md": b"continue\n"}
            run = {"run_id": "run--00", "boards": ["b"], "minutes": 60}
            workspace.write_workspace(Path(temp) / "ws", run, b"tools\n", lambda p: files.get(p, b"x"))
            self.assertEqual((Path(temp) / "ws" / "PROMPT.md").read_text(), "You have 60 minutes. - `b`\n\ntools\n")


class PreparedRun:
    """A scratch checkout with one prepared run on branch `trial`."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.runs = self.root / "runs"
        config = self.root / "gitconfig"
        config.write_text("[user]\n name = Test\n email = test@example.invalid\n")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=str(config), GIT_CONFIG_NOSYSTEM="1")
        for name in ("bench", "boards", "prompts", "results"):
            shutil.copytree(REPO / name, self.repo / name, ignore=shutil.ignore_patterns("__pycache__", "rows", "RESULTS.md"))
        for name in (".gitattributes", ".gitignore"):
            shutil.copy2(REPO / name, self.repo / name)
        self.cmd("git", "init", "-q", "-b", "main")
        self.cmd("git", "add", ".")
        self.cmd("git", "commit", "-qm", "Benchmark inputs")
        self.cmd("bench/start", "--track", "bare", "--agent", "test / model", "--tools", "prompts/tools/bare.md",
                 "--runs-dir", self.runs, "--boards", *BOARDS, "--branch", "trial")
        self.ws, = self.runs.iterdir()
        self.rid = self.ws.name
        self.log = self.root / "session.jsonl"
        claude_log(self.log)

    def cmd(self, *args, check=True):
        return subprocess.run(args, cwd=self.repo, env=self.env, capture_output=True, text=True, check=check)

    def finish(self, *args):
        result = self.cmd("bench/finish", self.rid, "--runs-dir", self.runs, "--transcript", self.log,
                          "--continues", "1", *args)
        return json.loads((self.repo / "submissions" / self.rid / "run.json").read_text()), result.stdout


class UncappedRunTest(PreparedRun, unittest.TestCase):
    def test_prompt_states_no_deadline_and_the_manifest_has_no_allotment(self):
        prompt = (self.ws / "PROMPT.md").read_text()
        self.assertIn("There is no deadline.", prompt)
        self.assertIn("cut off after 8 hours", prompt)
        self.assertNotIn("{", prompt)
        run = json.loads((self.ws / ".run.json").read_text())
        self.assertEqual((run["minutes"], run["ceiling_minutes"], run["prompt_version"]), (None, 480, 4))

    def test_declared_run_records_measured_usage_and_snapshot_history(self):
        self.cmd("bench/finish", self.rid, "--runs-dir", self.runs, "--mark-start")
        board = self.ws / "deliverables" / BOARDS[0]
        self.cmd("bench/snapshot", self.rid, "--runs-dir", self.runs, "--once")          # empty start
        (board / "board.kicad_sch").write_text("(kicad_sch)\n")
        self.cmd("bench/snapshot", self.rid, "--runs-dir", self.runs, "--once")
        unchanged = self.cmd("bench/snapshot", self.rid, "--runs-dir", self.runs, "--once")
        self.assertIn("unchanged", unchanged.stdout)
        (board / "board.kicad_pcb").write_text("(kicad_pcb)\n")
        (self.ws / ".done").write_text("1\n")

        run, printed = self.finish("--tokens", "5")
        self.assertEqual((run["end_reason"], run["declared_done"], run["over_ceiling"]), ("declared_done", True, False))
        self.assertEqual(run["tokens"], 698)                    # from the transcript, not --tokens
        self.assertIn("--tokens 5 ignored", printed)
        self.assertEqual((run["cost_usd"], run["tool_minutes"]), (0.75, 1.0))
        self.assertEqual(run["usage"]["tokens"]["output"], 352)
        self.assertEqual(run["attempted"], [BOARDS[0]])

        ref = f"refs/snapshots/{self.rid}"
        self.assertEqual(run["snapshots"]["ref"], ref)
        self.assertEqual(run["snapshots"]["count"], 3)          # empty, schematic, final state
        files = self.cmd("git", "ls-tree", "-r", "--name-only", ref).stdout.split()
        self.assertEqual(files, [f"{BOARDS[0]}/board.kicad_pcb", f"{BOARDS[0]}/board.kicad_sch"])
        authors = self.cmd("git", "log", "--format=%an %s", ref).stdout
        self.assertNotIn("Test", authors)                       # snapshot commits don't name the operator
        self.assertIn(ref, printed)                             # the push hint includes the snapshots
        # The loop a hand-driven operator leaves running now sees the run has ended.
        self.assertEqual(self.cmd("bench/snapshot", self.rid, "--runs-dir", self.runs).returncode, 0)

    def test_run_without_a_declaration_is_an_operator_stop(self):
        self.cmd("bench/finish", self.rid, "--runs-dir", self.runs, "--mark-start")
        run, printed = self.finish()
        self.assertEqual((run["end_reason"], run["declared_done"]), ("operator_stop", False))
        self.assertIn("never declared the run finished", printed)

    def test_driver_reported_ceiling_and_undeclared_tokens(self):
        self.cmd("bench/finish", self.rid, "--runs-dir", self.runs, "--mark-start")
        self.log.write_text("not a known format\n")
        run, printed = self.finish("--end-reason", "ceiling", "--tokens", "42", "--cost-usd", "1.5")
        self.assertEqual((run["end_reason"], run["tokens"], run["cost_usd"]), ("ceiling", 42, 1.5))
        self.assertTrue(run["tokens_declared_by_operator"])
        self.assertIn("operator-declared", printed)


FAKE_AGENT = """#!/usr/bin/env python3
# Stands in for the harness: one turn per invocation, as the driver launches it.
import json, pathlib, sys
sys.stdin.read()
ws = pathlib.Path.cwd()
resumed = "--resume" in sys.argv
mode = (ws.parent / "fake-mode").read_text().strip()
if mode == "works":
    if resumed:
        (ws / ".done").write_text("1\\n")
    else:
        (ws / "deliverables" / "00-simple-led" / "board.kicad_sch").write_text("(kicad_sch)\\n")
print(json.dumps({"type": "result", "total_cost_usd": 0.25 * (2 if resumed else 1),
                  "model_usage_since_last_result": {"m": {"inputTokens": 3, "outputTokens": 4}}}))
"""


class DriverTest(PreparedRun, unittest.TestCase):
    def drive(self, mode):
        side = self.runs / f".{self.rid}"
        (side / "bin").mkdir(parents=True)
        (side / "bin" / "kct").write_text("#!/bin/sh\nexit 127\n")
        (side / "mcp.json").write_text('{"mcpServers": {}}')
        (self.runs / "fake-mode").write_text(mode)
        fake = self.root / "fake-claude"
        fake.write_text(FAKE_AGENT)
        fake.chmod(0o755)
        self.cmd("bench/drive-claude-code-native", self.rid, "--runs-dir", self.runs, "--model", "m",
                 "--claude", fake, "--snapshot-seconds", "1")
        prompts = [json.loads(line)["text"] for line in (side / "transcript.jsonl").read_text().splitlines()
                   if '"driver"' in line]
        return json.loads((self.repo / "submissions" / self.rid / "run.json").read_text()), prompts

    def test_run_ends_when_a_turn_ends_with_the_declaration(self):
        run, prompts = self.drive("works")
        self.assertEqual((run["end_reason"], run["continue_prompts_sent"]), ("declared_done", 1))
        self.assertEqual(prompts[0], (self.ws / "PROMPT.md").read_text())
        self.assertTrue(prompts[1].startswith("You stopped without declaring the run finished."))
        self.assertEqual((run["tokens"], run["cost_usd"], run["attempted"]), (14, 0.5, [BOARDS[0]]))
        self.assertGreaterEqual(run["snapshots"]["count"], 2)

    def test_session_that_never_works_is_stopped_as_stalled(self):
        run, prompts = self.drive("idle")
        self.assertEqual((run["end_reason"], run["declared_done"]), ("stalled", False))
        self.assertEqual(len(prompts), 6)                       # the initial prompt and five continues


class RenderTest(unittest.TestCase):
    def test_table_shows_resources_and_marks_the_frontier(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(REPO / "results", root / "results", ignore=shutil.ignore_patterns("rows", "RESULTS.md"))
            (root / "boards" / "00-x").mkdir(parents=True)
            (root / "boards" / "00-x" / "board.toml").write_text("")
            (root / "results" / "rows").mkdir()
            (root / "results" / "prices.toml").write_text(
                '[models.m]\ninput = 10.0\ncache_read = 1.0\ncache_write = 12.0\noutput = 50.0\n')

            def row(rid, score, minutes, out_tokens, limit=None, **extra):
                return {"run_id": rid, "agent": rid, "track": "bare", "minutes": limit, "suite_score": score,
                        "manufacturable_count": 1, "boards": {"00-x": {"score": score, "manufacturable": True,
                                                                         "attempted": True}},
                        "judged_at": "2026-01-01", "elapsed_minutes": minutes, "tokens": out_tokens,
                        "tokens_by_model": {"m": {"input": 0, "cache_read": 0, "cache_write": 0, "output": out_tokens}},
                        "end_reason": "declared_done", **extra}
            rows = [row("fast", 70.0, 30.0, 1_000_000, tool_minutes=12.0, curve=[[0, 0, 0], [20, 1, 1], [70, 1, 1]]),
                    row("best", 90.0, 200.0, 4_000_000),
                    row("worse", 60.0, 250.0, 5_000_000),      # beaten by both on every axis
                    {**row("old", 80.0, None, None, limit=60), "tokens_by_model": None}]
            for r in rows:
                (root / "results" / "rows" / f"{r['run_id']}.json").write_text(json.dumps(r))
            subprocess.run([sys.executable, str(root / "results" / "render")], check=True, capture_output=True)
            text = (root / "results" / "RESULTS.md").read_text()
            lines = {name: next(line for line in text.split("## Score, time and spend")[1].splitlines()
                                if f"`{name}`" in line) for name in ("fast", "best", "worse")}
            self.assertTrue(lines["fast"].startswith("| ◆ |") and lines["best"].startswith("| ◆ |"))
            self.assertTrue(lines["worse"].startswith("|  |"))
            self.assertIn("| 70.0 | 1 | 1 | 30 | 12 | 1.0 | 50.00 | declared_done |", lines["fast"])
            self.assertNotIn("`old`", text.split("## Score, time and spend")[1].split("## All runs")[0])
            board = text.split("## Leaderboard")[1].split("## Score")[0]
            self.assertIn("| old | bare | 60 min | 1 | **80.0** | 1 | – | – | – |", board)
            self.assertIn("| best | bare | none | 1 | **90.0** | 1 | 200 | 4.0 | 200.00 |", board)


if __name__ == "__main__":
    unittest.main()
