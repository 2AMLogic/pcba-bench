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

    def test_claude_mcp_calls_are_counted_once_per_tool_use(self):
        def assistant(mid, content):
            return {"type": "assistant", "timestamp": "2026-01-01T00:00:10Z", "parent_tool_use_id": None,
                    "message": {"id": mid, "model": "model-a", "content": content,
                                "usage": {"input_tokens": 1, "cache_read_input_tokens": 0,
                                          "cache_creation_input_tokens": 0, "output_tokens": 1}}}

        def call(tid, name):
            return {"type": "tool_use", "id": tid, "name": name, "input": {}}

        events = [
            # The tools a connected server offers are not calls.
            {"type": "system", "subtype": "init", "tools": ["mcp__kct__route", "mcp__kct__export"]},
            assistant("m1", [call("t1", "mcp__kct__route")]),
            assistant("m1", [call("t1", "mcp__kct__route")]),        # the same block, logged again
            assistant("m2", [call("t2", "Bash")]),
            assistant("m3", [call("t3", "mcp__kct__export")]),
            assistant("m4", [call("t4", "mcp__docs__search")]),
            {"type": "result", "total_cost_usd": 0, "model_usage_since_last_result": {}},
        ]
        self.log.write_text("".join(json.dumps(e) + "\n" for e in events))
        self.assertEqual(usage.measure(self.log)["mcp_calls"],
                         {"total": 3, "by_server": {"docs": 1, "kct": 2}})

    def test_codex_mcp_calls_are_counted_once_per_item(self):
        item = {"id": "m1", "type": "mcpToolCall", "server": "kct", "tool": "route"}
        events = [
            {"method": "item/started", "params": {"item": item}},
            {"method": "item/completed", "params": {"item": {**item, "status": "completed"}}},
            {"method": "item/completed", "params": {"item": {**item, "id": "m2"}}},
            {"method": "turn/completed", "params": {"turn": {"status": "completed"}}},
        ]
        self.log.write_text("".join(json.dumps(e) + "\n" for e in events))
        self.assertEqual(usage.measure(self.log)["mcp_calls"], {"total": 2, "by_server": {"kct": 2}})

        events = [
            {"type": "thread.started", "thread_id": "t1", "model": "gpt-6.1-sol"},
            {"type": "turn.started"},
            {"type": "item.started", "item": {"id": "i1", "type": "mcp_tool_call", "server": "kct"}},
            {"type": "item.completed", "item": {"id": "i1", "type": "mcp_tool_call", "server": "kct"}},
            {"type": "item.completed", "item": {"id": "i2", "type": "command_execution"}},
            {"type": "turn.completed", "usage": {"input_tokens": 3, "output_tokens": 1}},
        ]
        self.log.write_text("".join(json.dumps(e) + "\n" for e in events))
        self.assertEqual(usage.measure(self.log)["mcp_calls"], {"total": 1, "by_server": {"kct": 1}})

    def test_rollout_counts_mcp_calls_and_unread_formats_report_none(self):
        events = [
            {"timestamp": "2026-12-08T00:00:00Z", "type": "session_meta", "payload": {"id": "s1"}},
            {"timestamp": "2026-12-08T00:00:01Z", "type": "turn_context", "payload": {"model": "gpt-6-astra"}},
            {"timestamp": "2026-12-08T00:00:02Z", "type": "response_item",
             "payload": {"type": "mcp_call", "server": "kct", "tool": "route", "arguments": {}}},
            {"timestamp": "2026-12-08T00:00:03Z", "type": "event_msg", "payload": {
                "type": "token_count", "info": {"total_token_usage": {"input_tokens": 5, "output_tokens": 1}}}},
            {"timestamp": "2026-12-08T00:00:04Z", "type": "event_msg", "payload": {"type": "task_complete"}},
        ]
        self.log.write_text("".join(json.dumps(e) + "\n" for e in events))
        self.assertEqual(usage.measure(self.log)["mcp_calls"], {"total": 1, "by_server": {"kct": 1}})
        self.log.write_text("plain text\n")                           # no count is available, not a zero
        self.assertIsNone(usage.measure(self.log)["mcp_calls"])

    def test_a_turn_killed_before_its_result_is_counted_and_marked(self):
        claude_log(self.log, cut_off=True)
        m = usage.measure(self.log)
        self.assertFalse(m["complete"])
        self.assertEqual(m["models"]["model-a"]["cache_read"], 200 + 100)
        self.assertEqual(m["models"]["model-a"]["output"], 300 + 7)

    def test_codex_cached_tokens_and_model_extraction(self):
        total = {"inputTokens": 1000, "cachedInputTokens": 900, "cacheWriteInputTokens": 0,
                 "outputTokens": 50, "reasoningOutputTokens": 20, "totalTokens": 1050}
        events = [
            {"method": "driver/session", "params": {"thread_id": "a", "model": "gpt-6.1-sol"}},
            {"method": "thread/tokenUsage/updated", "params": {"threadId": "a", "tokenUsage": {"total": {"inputTokens": 1}}}},
            {"method": "thread/tokenUsage/updated", "params": {"threadId": "a", "tokenUsage": {"total": total}}},
            {"method": "item/completed", "params": {"item": {"type": "commandExecution", "id": "x",
                                                             "startedAtMs": 1000, "completedAtMs": 4500}}},
            {"method": "turn/completed", "params": {"turn": {"status": "completed"}}},
        ]
        self.log.write_text("".join(json.dumps(e) + "\n" for e in events))
        m = usage.measure(self.log)
        self.assertEqual(list(m["models"]), ["gpt-6.1-sol"])
        self.assertEqual(m["tokens"], {"input": 100, "cache_read": 900, "cache_write": 0, "output": 50,
                                       "reasoning": 20, "total": 1050})
        self.assertEqual((m["tool_seconds"], m["complete"]), (3.5, True))

    def test_codex_native_session_rollout_deduplicates_totals_and_tracks_tools(self):
        events = [
            {"timestamp": "2026-12-08T00:00:00Z", "type": "session_meta", "payload": {"id": "s1"}},
            {"timestamp": "2026-12-08T00:00:01Z", "type": "turn_context", "payload": {"model": "gpt-6-astra"}},
            {"timestamp": "2026-12-08T00:00:02Z", "type": "event_msg", "payload": {"type": "task_started"}},
            {"timestamp": "2026-12-08T00:00:05Z", "type": "response_item",
             "payload": {"type": "function_call", "call_id": "c1", "name": "shell"}},
            {"timestamp": "2026-12-08T00:00:15Z", "type": "response_item",
             "payload": {"type": "function_call_output", "call_id": "c1", "output": "ok"}},
            {"timestamp": "2026-12-08T00:00:16Z", "type": "event_msg", "payload": {
                "type": "token_count", "info": {"total_token_usage": {
                    "input_tokens": 500, "cached_input_tokens": 400, "output_tokens": 40, "reasoning_output_tokens": 10}}}},
            # Duplicate identical total_token_usage emission must not double count.
            {"timestamp": "2026-12-08T00:00:17Z", "type": "event_msg", "payload": {
                "type": "token_count", "info": {"total_token_usage": {
                    "input_tokens": 500, "cached_input_tokens": 400, "output_tokens": 40, "reasoning_output_tokens": 10}}}},
            {"timestamp": "2026-12-08T00:00:20Z", "type": "event_msg", "payload": {"type": "task_complete"}},
        ]
        self.log.write_text("".join(json.dumps(e) + "\n" for e in events))
        m = usage.measure(self.log)
        self.assertEqual(m["source"], "codex session")
        self.assertEqual(m["models"], {"gpt-6-astra": {"input": 100, "cache_read": 400, "cache_write": 0,
                                                       "output": 40, "reasoning": 10}})
        self.assertEqual((m["tokens"]["total"], m["tool_seconds"], m["turns"], m["complete"]), (540, 10.0, 1, True))

    def test_codex_exec_json_log(self):
        events = [
            {"type": "thread.started", "thread_id": "t1", "model": "gpt-6.1-sol"},
            {"type": "turn.started"},
            {"type": "item.started", "timestamp": "2026-12-08T00:00:10Z",
             "item": {"id": "i1", "type": "command_execution"}},
            {"type": "item.completed", "timestamp": "2026-12-08T00:00:18Z",
             "item": {"id": "i1", "type": "command_execution"}},
            {"type": "turn.completed", "usage": {"input_tokens": 300, "cached_input_tokens": 200, "output_tokens": 25}},
        ]
        self.log.write_text("".join(json.dumps(e) + "\n" for e in events))
        m = usage.measure(self.log)
        self.assertEqual(m["source"], "codex exec")
        self.assertEqual(m["models"]["gpt-6.1-sol"]["input"], 100)
        self.assertEqual(m["models"]["gpt-6.1-sol"]["cache_read"], 200)
        self.assertEqual((m["tokens"]["total"], m["tool_seconds"], m["complete"]), (325, 8.0, True))

    def test_opencode_stream_and_export_logs(self):
        stream = [
            {"type": "step_start", "timestamp": 1000, "sessionID": "ses_1",
             "part": {"id": "p1", "sessionID": "ses_1", "messageID": "m1", "type": "step-start"}},
            {"type": "tool_use", "timestamp": 2000, "sessionID": "ses_1",
             "part": {"id": "p2", "sessionID": "ses_1", "messageID": "m1", "type": "tool",
                      "state": {"status": "completed", "time": {"start": 1500, "end": 6500}}}},
            {"type": "step_finish", "timestamp": 7000, "sessionID": "ses_1",
             "part": {"id": "p3", "sessionID": "ses_1", "messageID": "m1", "type": "step-finish",
                      "reason": "stop", "cost": 0, "tokens": {
                          "input": 200, "output": 30, "reasoning": 15, "cache": {"read": 100, "write": 50}}}},
        ]
        self.log.write_text("".join(json.dumps(e) + "\n" for e in stream))
        m = usage.measure(self.log, default_model="glm-5.3")
        self.assertEqual(m["source"], "opencode stream-json")
        self.assertEqual(m["models"]["glm-5.3"], {"input": 200, "cache_read": 100, "cache_write": 50,
                                                  "output": 45, "reasoning": 15})
        self.assertIsNone(m["cost_usd_reported"])               # cost=0 on a coding plan is not free ($0)
        self.assertEqual((m["tokens"]["total"], m["tool_seconds"], m["complete"]), (395, 5.0, True))

        export_doc = {
            "info": {"id": "ses_1", "version": "1.19.6"},
            "messages": [
                {"info": {"id": "u1", "role": "user"}, "parts": []},
                {"info": {"id": "a1", "role": "assistant", "modelID": "glm-5.3", "finish": "stop", "cost": 0.42,
                          "tokens": {"input": 100, "output": 20, "reasoning": 10, "cache": {"read": 50, "write": 0}}},
                 "parts": [{"type": "tool", "state": {"time": {"start": 1000, "end": 4000}}}]},
            ],
        }
        self.log.write_text(json.dumps(export_doc, indent=2))
        m2 = usage.measure(self.log)
        self.assertEqual(m2["source"], "opencode export")
        self.assertEqual(m2["models"]["glm-5.3"]["output"], 30)
        self.assertEqual((m2["cost_usd_reported"], m2["tool_seconds"], m2["complete"]), (0.42, 3.0, True))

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
        self.assertEqual((run["harness"], run["model"], run["agent"]), ("test", "model", "test / model"))

    def test_structured_harness_and_model_flags(self):
        extra_runs = self.root / "structured-runs"
        self.cmd("bench/start", "--harness", "opencode", "--model", "glm-5.3", "--track", "bare",
                 "--tools", "prompts/tools/bare.md", "--runs-dir", extra_runs,
                 "--boards", *BOARDS, "--no-branch")
        ws, = extra_runs.iterdir()
        run = json.loads((ws / ".run.json").read_text())
        self.assertEqual((run["harness"], run["model"], run["agent"]), ("opencode", "glm-5.3", "opencode / glm-5.3"))

    def test_first_n_abbreviated_suite_limits_workspace_and_prompt(self):
        extra_runs = self.root / "first-n-runs"
        self.cmd("git", "switch", "-q", "main")
        self.cmd("bench/start", "--harness", "codex-cli", "--model", "gpt-6.1-sol", "--track", "bare",
                 "--tools", "prompts/tools/bare.md", "--runs-dir", extra_runs,
                 "--first", "3", "--branch", "abbrev-first-3")
        ws, = extra_runs.iterdir()
        run = json.loads((ws / ".run.json").read_text())
        expected = ["00-simple-led", "01-voltage-divider", "02-charlieplex-led"]
        self.assertEqual(run["boards"], expected)
        self.assertEqual(sorted(p.name for p in (ws / "boards").iterdir()), expected)
        self.assertEqual(sorted(p.name for p in (ws / "deliverables").iterdir()), expected)
        prompt = (ws / "PROMPT.md").read_text()
        self.assertIn("from the 3 customer briefs", prompt)
        self.assertIn("mean over all 3 boards", prompt)
        instructions = (self.repo / "submissions" / ws.name / "TEST_INSTRUCTIONS.md").read_text()
        self.assertIn("abbreviated — first 3 of 10 boards", instructions)

        bad_zero = self.cmd("bench/start", "--harness", "codex-cli", "--model", "gpt-6.1-sol", "--track", "bare",
                            "--tools", "prompts/tools/bare.md", "--runs-dir", extra_runs,
                            "--first", "0", "--no-branch", check=False)
        self.assertNotEqual(bad_zero.returncode, 0)
        bad_both = self.cmd("bench/start", "--harness", "codex-cli", "--model", "gpt-6.1-sol", "--track", "bare",
                            "--tools", "prompts/tools/bare.md", "--runs-dir", extra_runs,
                            "--first", "2", "--boards", *BOARDS, "--no-branch", check=False)
        self.assertNotEqual(bad_both.returncode, 0)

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

    def test_mcp_calls_are_recorded_per_run(self):
        self.cmd("bench/finish", self.rid, "--runs-dir", self.runs, "--mark-start")
        run, printed = self.finish()
        self.assertEqual((run["mcp_calls"], run["leak_scan"]["hits"]), ({"total": 0, "by_server": {}}, []))
        self.assertIn("MCP calls 0", printed)

    def test_an_undeclared_mcp_server_is_flagged_but_the_declared_cli_is_not(self):
        extra = self.root / "cli-runs"
        self.cmd("git", "switch", "-q", "main")
        self.cmd("bench/start", "--harness", "claude-code", "--model", "model", "--track", "kicad-tools-cli",
                 "--tools", "prompts/tools/kicad-tools-cli.md", "--runs-dir", extra,
                 "--boards", *BOARDS, "--branch", "cli")
        ws, = extra.iterdir()
        def cli(tid, name):
            tool = {"type": "tool_use", "id": tid, "name": name, "input": {"command": "kct --version"}}
            return {"type": "assistant", "timestamp": "2026-01-01T00:03:00Z", "parent_tool_use_id": None,
                    "message": {"id": tid, "model": "model-a", "content": [tool],
                                "usage": {"input_tokens": 1, "cache_read_input_tokens": 0,
                                          "cache_creation_input_tokens": 0, "output_tokens": 1}}}

        with self.log.open("a") as log:
            for tid, name in (("t8", "Bash"), ("t9", "mcp__kct__route")):
                log.write(json.dumps(cli(tid, name)) + "\n")
        self.cmd("bench/finish", ws.name, "--runs-dir", extra, "--mark-start")
        self.cmd("bench/finish", ws.name, "--runs-dir", extra, "--transcript", self.log, "--continues", "0")
        run = json.loads((self.repo / "submissions" / ws.name / "run.json").read_text())
        self.assertEqual(run["mcp_calls"], {"total": 1, "by_server": {"kct": 1}})
        self.assertEqual(run["leak_scan"]["hits"], ["kicad-tools-cli track used undeclared MCP server kct (1 calls)"])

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
import json, os, pathlib, sys
sys.stdin.read()
ws = pathlib.Path.cwd()
resumed = "--resume" in sys.argv
mode = (ws.parent / "fake-mode").read_text().strip()
if mode == "works":
    if resumed:
        (ws / ".done").write_text("1\\n")
    else:
        # `fake-path` set: the "schematic" is the first entry of the PATH the session was given.
        content = os.environ["PATH"].split(os.pathsep)[0] if (ws.parent / "fake-path").exists() else "(kicad_sch)"
        (ws / "deliverables" / "00-simple-led" / "board.kicad_sch").write_text(content + "\\n")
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

    def test_command_line_only_track_runs_on_the_kct_venv_with_no_server(self):
        extra = self.root / "cli-runs"
        self.cmd("git", "switch", "-q", "main")
        self.cmd("bench/start", "--harness", "claude-code", "--model", "model", "--track", "kicad-tools-cli",
                 "--tools", "prompts/tools/kicad-tools-cli.md", "--runs-dir", extra,
                 "--boards", *BOARDS, "--branch", "cli")
        ws, = extra.iterdir()
        side = extra / f".{ws.name}"
        (side / "kct" / "bin").mkdir(parents=True)
        (side / "kct" / "bin" / "kct").write_text("#!/bin/sh\nexit 0\n")
        (side / "mcp.json").write_text('{"mcpServers": {}}')
        (extra / "fake-mode").write_text("works")
        (extra / "fake-path").write_text("")
        fake = self.root / "fake-claude"
        fake.write_text(FAKE_AGENT)
        fake.chmod(0o755)
        self.cmd("bench/drive-claude-code-native", ws.name, "--runs-dir", extra, "--model", "m",
                 "--claude", fake, "--snapshot-seconds", "1")
        record = self.repo / "submissions" / ws.name
        run = json.loads((record / "run.json").read_text())
        self.assertEqual((run["end_reason"], run["mcp_calls"], run["leak_scan"]["clean"]),
                         ("declared_done", {"total": 0, "by_server": {}}, True))
        first_on_path = (record / "deliverables" / BOARDS[0] / "board.kicad_sch").read_text().strip()
        self.assertEqual(first_on_path, str(side / "kct" / "bin"))

    def test_driver_refuses_a_session_offering_a_server_the_track_does_not_declare(self):
        side = self.runs / f".{self.rid}"
        (side / "bin").mkdir(parents=True)
        (side / "bin" / "kct").write_text("#!/bin/sh\nexit 127\n")
        (side / "mcp.json").write_text('{"mcpServers": {"kct": {"command": "kct", "args": ["mcp", "serve"]}}}')
        refused = self.cmd("bench/drive-claude-code-native", self.rid, "--runs-dir", self.runs, "--model", "m",
                           "--claude", "true", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("must register no MCP server for the bare track; found ['kct']", refused.stderr)
        self.assertFalse((side / "transcript.jsonl").exists())

    def test_session_that_never_works_is_stopped_as_stalled(self):
        run, prompts = self.drive("idle")
        self.assertEqual((run["end_reason"], run["declared_done"]), ("stalled", False))
        self.assertEqual(len(prompts), 6)                       # the initial prompt and five continues


class RenderTest(unittest.TestCase):
    def _render(self, rows, prices_toml, board_names=("00-x",), manifests=()):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(REPO / "results", root / "results", ignore=shutil.ignore_patterns("rows", "RESULTS.md"))
            for name in board_names:
                (root / "boards" / name).mkdir(parents=True)
                (root / "boards" / name / "board.toml").write_text("")
            (root / "results" / "rows").mkdir()
            (root / "results" / "prices.toml").write_text(prices_toml)
            for r in rows:
                (root / "results" / "rows" / f"{r['run_id']}.json").write_text(json.dumps(r))
            for run in manifests:
                folder = root / "submissions" / run["run_id"]
                folder.mkdir(parents=True)
                (folder / "run.json").write_text(json.dumps(run))
            subprocess.run([sys.executable, str(root / "results" / "render")], check=True, capture_output=True)
            return (root / "results" / "RESULTS.md").read_text()

    def test_combo_leaderboard_pareto_tiers_ranks_efficiency_and_archive(self):
        def row(rid, model, harness, score, mfr, minutes, out_tokens, limit=None, **extra):
            return {"run_id": rid, "harness": harness, "model": model, "agent": f"{harness} / {model}",
                    "track": "bare", "minutes": limit, "suite_score": score, "manufacturable_count": mfr,
                    "boards": {"00-x": {"score": score, "manufacturable": mfr > 0, "attempted": True}},
                    "judged_at": "2026-12-08", "elapsed_minutes": minutes, "tokens": out_tokens,
                    "tokens_by_model": {"m": {"input": 0, "cache_read": 0, "cache_write": 0, "output": out_tokens}},
                    "end_reason": "declared_done", **extra}

        prices = '[models.m]\ninput = 10.0\ncache_read = 1.0\ncache_write = 12.0\noutput = 50.0\n'
        rows = [
            # Combo A (F1): fastest & cheapest (repeated twice to verify averaging: score 70, 30m, $50, 1 Mfr)
            row("fast-1", "model-fast", "codex-cli", 68.0, 1, 28.0, 900_000, tool_minutes=10.0,
                curve=[[0, 0, 0], [20, 1, 1]]),
            row("fast-2", "model-fast", "codex-cli", 72.0, 1, 32.0, 1_100_000, tool_minutes=14.0,
                curve=[[0, 0, 0], [25, 1, 1]]),
            # Combo B (F1): highest quality (score 90, 200m, $200, 2 Mfr -> $100/Mfr, 100.0 min/Mfr)
            row("best-1", "model-best", "claude-code", 90.0, 2, 200.0, 4_000_000),
            # Combo C (F2): dominated by F1 (model-fast beats it on time/cost; model-best beats it on quality/time?
            # Here model-fast beats it on ALL 3: score 70 >= 65, time 30 <= 120, cost 50 <= 100)
            row("mid-1", "model-mid", "opencode", 65.0, 1, 120.0, 2_000_000),
            # Combo D (0 Mfr): excluded from Pareto frontier when other combos have Mfr > 0
            row("worst-1", "model-worst", "opencode", 60.0, 0, 250.0, 5_000_000),
            # Legacy v2 run (60 min fixed limit): must be archived separately
            {**row("old-1", "model-old", "claude-code", 80.0, 1, 60.0, 2_000_000, limit=60),
             "tokens_by_model": None, "cost_usd": 12.5},
        ]
        text = self._render(rows, prices)
        open_section = text.split("## Leaderboard (open-ended)")[1].split("### Open-ended runs")[0]
        runs_section = text.split("### Open-ended runs")[1].split("## Archived: Protocol v2")[0]
        archive_section = text.split("## Archived: Protocol v2")[1]

        combo_line = lambda m: next(line for line in open_section.splitlines() if f"| {m} |" in line)  # noqa: E731
        self.assertIn("| **F1** | model-best | claude-code | bare | 1 | **90.0** | 2 | 200 | $200.00 | 4.0 | $100.00 | 100.0 | #1 | #3 | #3 |",
                      combo_line("model-best"))
        self.assertIn("| **F1** | model-fast | codex-cli | bare | 2 | **70.0** | 1 | 30 | $50.00 | 1.0 | $50.00 | 30.0 | #2 | #1 | #1 |",
                      combo_line("model-fast"))
        self.assertIn("| F2 | model-mid | opencode | bare | 1 | **65.0** | 1 | 120 | $100.00 | 2.0 | $100.00 | 120.0 | #3 | #2 | #2 |",
                      combo_line("model-mid"))
        self.assertIn("| – | model-worst | opencode | bare | 1 | **60.0** | 0 | 250 | $250.00 | 5.0 | – | – | #4 | – | – |",
                      combo_line("model-worst"))
        self.assertNotIn("model-old", open_section)
        self.assertNotIn("`old-1`", runs_section)
        self.assertIn("`fast-1`", runs_section)
        self.assertIn("| model-old | claude-code | bare | 60 min | 1 | **80.0** | 1 | 60 | – | 2.0 | $12.50* |", archive_section)

    def test_unjudged_runs_are_listed_apart_from_every_leaderboard(self):
        def finished(rid, **extra):
            return {"run_id": rid, "track": "kicad-tools-cli", "harness": "claude-code", "model": "claude-haiku-5-5",
                    "boards": ["00-x"], "finished_at": "2026-12-08T18:46:14+00:00", "started_at": "2026-12-08T18:30:44+00:00",
                    "elapsed_minutes": 15.5, "tool_minutes": 2.9, "tokens": 4_309_123, "cost_usd": 0.36,
                    "end_reason": "declared_done", "attempted": ["00-x"],
                    "usage": {"models": {"claude-haiku-5-5": {"input": 90, "cache_read": 3_970_738, "cache_write": 253_204,
                                                              "output": 85_091}}},
                    "mcp_calls": {"total": 0, "by_server": {}}, **extra}

        scored = {"run_id": "run--scored", "harness": "claude-code", "model": "claude-a", "track": "bare", "minutes": None,
                  "suite_score": 80.0, "manufacturable_count": 1, "boards": {"00-x": {"score": 80.0, "manufacturable": True, "attempted": True}},
                  "judged_at": "2026-12-08", "elapsed_minutes": 100.0, "tokens": 5_000_000, "cost_usd": 10.0, "end_reason": "declared_done"}
        price = '[models."claude-haiku-5-5"]\ninput = 0.1\ncache_read = 0.01\ncache_write = 0.125\noutput = 0.5\n'
        text = self._render([scored], price, manifests=[
            finished("run--da7cee3e", publication={"ref": "trial/haiku-kct-f3", "scrubbed": {"$HOME": 700, "<user>": 49}}),
            finished("run--older", mcp_calls=None),
            {**finished("run--unstarted"), "finished_at": None},       # prepared, never finished: not a result
        ])
        before, unjudged = text.split("## Unjudged runs")
        self.assertIn("| 1 | **80.0** |", before)                      # the scored leaderboard is unchanged
        self.assertNotIn("run--da7cee3e", before)                      # and no unjudged run reaches it
        section = unjudged.split("## Judge calibration")[0]
        self.assertIn("**they have no score, no Manufacturable count and no place on any leaderboard above**", section)
        self.assertIn("Local machine paths were replaced", section)
        # list price for every model: no `*`. `not recorded` for an archive from before the count existed.
        self.assertIn("| claude-haiku-5-5 | claude-code | kicad-tools-cli | 1/1 | 16 | 3 | 4.3 | $0.11 | declared_done | 0 | `run--da7cee3e` |",
                      section)
        self.assertIn("| declared_done | not recorded | `run--older` |", section)
        self.assertNotIn("run--unstarted", text)
        self.assertNotIn("run--scored", section)                       # a judged run is not listed again

    def test_token_fallback_when_some_models_lack_prices(self):
        rows = [
            {"run_id": "a", "harness": "claude-code", "model": "claude-a", "track": "bare", "minutes": None,
             "suite_score": 80.0, "manufacturable_count": 1, "boards": {"00-x": {"score": 80.0, "manufacturable": True, "attempted": True}},
             "judged_at": "2026-12-08", "elapsed_minutes": 100.0, "tokens": 5_000_000, "cost_usd": 10.0, "end_reason": "declared_done"},
            {"run_id": "b", "harness": "codex-cli", "model": "codex-b", "track": "bare", "minutes": None,
             "suite_score": 85.0, "manufacturable_count": 1, "boards": {"00-x": {"score": 85.0, "manufacturable": True, "attempted": True}},
             "judged_at": "2026-12-08", "elapsed_minutes": 90.0, "tokens": 2_000_000, "cost_usd": None, "end_reason": "declared_done"},
        ]
        text = self._render(rows, "")
        open_section = text.split("## Leaderboard (open-ended)")[1].split("### Open-ended runs")[0]
        self.assertIn("fall back to **total tokens**", open_section)
        # codex-b dominates claude-a on score (85>80), time (90<100), and tokens (2M<5M)
        self.assertIn("| **F1** | codex-b |", open_section)
        self.assertIn("| F2 | claude-a |", open_section)

    def test_abbreviated_subsets_rank_separately_from_full_suite(self):
        suite = ("00-a", "01-b", "02-c")
        prices = '[models.m]\ninput = 0.0\ncache_read = 0.0\ncache_write = 0.0\noutput = 10.0\n'

        def mk(rid, model, boards, score, mfr, minutes, out_tok):
            return {
                "run_id": rid, "harness": "codex-cli", "model": model, "track": "bare", "minutes": None,
                "suite_score": score, "manufacturable_count": mfr, "boards_in_suite": len(boards),
                "suite_boards": list(boards),
                "boards": {b: {"score": score, "manufacturable": True, "attempted": True} for b in boards},
                "judged_at": "2026-12-08", "elapsed_minutes": minutes, "tokens": out_tok,
                "tokens_by_model": {"m": {"input": 0, "cache_read": 0, "cache_write": 0, "output": out_tok}},
                "end_reason": "declared_done",
            }

        rows = [
            mk("full-1", "full-model", suite, 85.0, 3, 90.0, 3_000_000),
            # First 2 boards: faster/cheaper/higher score, must NOT compete on the full-suite frontier.
            mk("f2-win", "fast-2", suite[:2], 98.0, 2, 15.0, 500_000),
            mk("f2-lose", "slow-2", suite[:2], 80.0, 1, 40.0, 1_500_000),
            # Custom non-prefix subset: its own leaderboard.
            mk("cust-1", "custom-model", ("00-a", "02-c"), 90.0, 2, 25.0, 800_000),
        ]
        text = self._render(rows, prices, board_names=suite)
        full_sec = text.split("## Leaderboard (open-ended)")[1].split("## Abbreviated leaderboards")[0]
        abbrev_sec = text.split("## Abbreviated leaderboards")[1]
        first2_sec = abbrev_sec.split("### First 2 boards (00–01)")[1].split("### Custom subset")[0]
        custom_sec = abbrev_sec.split("### Custom subset (2 boards: 00, 02)")[1]

        self.assertIn("| **F1** | full-model |", full_sec)
        self.assertNotIn("fast-2", full_sec)
        self.assertNotIn("custom-model", full_sec)
        self.assertIn("| **F1** | fast-2 |", first2_sec)
        self.assertIn("| F2 | slow-2 |", first2_sec)
        self.assertIn("| 00 | 01 | Run |", first2_sec)
        self.assertNotIn("| 02 |", first2_sec)
        self.assertIn("| **F1** | custom-model |", custom_sec)
        self.assertIn("| 00 | 02 | Run |", custom_sec)

    def test_incomplete_run_cannot_steal_pareto_frontier_and_scoring_review_triage(self):
        suite = ("00-a", "01-b")
        prices = '[models.m]\ninput = 0.0\ncache_read = 0.0\ncache_write = 0.0\noutput = 10.0\n'
        rows = [
            {"run_id": "full", "harness": "claude-code", "model": "complete-m", "track": "bare", "minutes": None,
             "suite_score": 90.0, "manufacturable_count": 2, "boards_in_suite": 2, "suite_boards": list(suite),
             "boards": {b: {"score": 90.0, "manufacturable": True, "attempted": True} for b in suite},
             "judged_at": "2026-12-08", "elapsed_minutes": 30.0, "tokens": 2_000_000,
             "tokens_by_model": {"m": {"input": 0, "cache_read": 0, "cache_write": 0, "output": 2_000_000}},
             "end_reason": "declared_done"},
            # Bailed after 1 board in 5m / $1: must be marked `incomplete`, not F1!
            {"run_id": "bail", "harness": "claude-code", "model": "bail-m", "track": "kicad-tools", "minutes": None,
             "suite_score": 45.0, "manufacturable_count": 1, "boards_in_suite": 2, "suite_boards": list(suite),
             "boards": {"00-a": {"score": 90.0, "manufacturable": True, "attempted": True},
                        "01-b": {"score": 0.0, "manufacturable": False, "attempted": False}},
             "judged_at": "2026-12-08", "elapsed_minutes": 5.0, "tokens": 100_000,
             "tokens_by_model": {"m": {"input": 0, "cache_read": 0, "cache_write": 0, "output": 100_000}},
             "end_reason": "declared_done"},
        ]
        text = self._render(rows, prices, board_names=suite)
        open_sec = text.split("## Leaderboard (open-ended)")[1].split("### Open-ended runs")[0]
        self.assertIn("| **F1** | complete-m |", open_sec)
        self.assertIn("| incomplete | bail-m |", open_sec)

        # Verify scoring.aggregate ignores single-judge F=0 false-claim spread for human review
        sys.path.insert(0, str(REPO / "judging"))
        import scoring
        base_j = lambda f_claim: {  # noqa: E731
            "requirements": [{"id": "R1", "verdict": "met"}],
            "criteria": {c: {"score": 4} for c in "ABCDEF"},
            "false_claims": ["minor discrepancy"] if f_claim else [],
        }
        gates = {"schematic_present": True, "pcb_present": True, "erc_errors": 0,
                 "drc_errors": 0, "unconnected_items": 0, "lvs_matches": True}
        agg = scoring.aggregate({"a": base_j(True), "b": base_j(False), "c": base_j(False)}, gates, {"R1": True})
        self.assertEqual(agg["median"]["F"], 4.0)
        self.assertEqual(agg["spread"]["F"], 4.0)
        self.assertEqual(agg["needs_human_review"], [])

        # Core A spread >= 2 still triggers human review
        bad_a = base_j(False)
        bad_a["criteria"]["A"]["score"] = 2
        agg2 = scoring.aggregate({"a": bad_a, "b": base_j(False), "c": base_j(False)}, gates, {"R1": True})
        self.assertIn("A", agg2["needs_human_review"])


if __name__ == "__main__":
    unittest.main()
