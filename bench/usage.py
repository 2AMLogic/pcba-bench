"""Measure a run from its transcript: tokens by class and model, harness-reported cost, time in tools (PROTOCOL.md §4).

    python3 bench/usage.py path/to/transcript.jsonl

Token classes are normalized across harnesses:

    input        prompt tokens billed at the full input rate (not served from cache)
    cache_read   prompt tokens served from the provider's cache
    cache_write  prompt tokens written to the cache
    output       generated tokens, reasoning included
    reasoning    the part of `output` spent on reasoning, where the harness reports it

Known formats: Claude Code `--output-format stream-json` logs and Codex app-server notification logs.
Anything else returns `source: unknown` with no figures; `bench/finish` then records what the
operator declares, marked as declared.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

CLASSES = ("input", "cache_read", "cache_write", "output", "reasoning")


def _epoch(stamp: str) -> float:
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()


def _union_seconds(intervals: list[tuple[float, float]]) -> float:
    """Wall time covered by at least one interval: parallel tool calls are not counted twice."""
    total, end = 0.0, float("-inf")
    for start, stop in sorted(intervals):
        if stop <= end:
            continue
        total += stop - max(start, end)
        end = stop
    return total


def _claude(events: list[dict]) -> dict:
    models: dict[str, dict] = {}
    cost = None
    api_ms = 0
    turns = 0
    pending: dict[str, dict] = {}      # assistant messages since the last result event
    open_tools: dict[str, float] = {}
    intervals: list[tuple[float, float]] = []
    last_t = None

    def add(model: str, usage: dict) -> None:
        m = models.setdefault(model, dict.fromkeys(CLASSES, 0))
        for name in CLASSES:
            m[name] += usage.get(name, 0)

    for ev in events:
        if ev.get("timestamp"):
            last_t = _epoch(ev["timestamp"])
        kind = ev.get("type")
        if kind == "assistant":
            msg = ev.get("message") or {}
            if msg.get("id"):
                pending[msg["id"]] = msg
            if not ev.get("parent_tool_use_id") and last_t is not None:
                for block in msg.get("content") or []:
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        open_tools[block["id"]] = last_t
        elif kind == "user" and not ev.get("parent_tool_use_id") and last_t is not None:
            content = (ev.get("message") or {}).get("content")
            for block in content if isinstance(content, list) else []:
                if isinstance(block, dict) and block.get("type") == "tool_result":
                    began = open_tools.pop(block.get("tool_use_id"), None)
                    if began is not None:
                        intervals.append((began, last_t))
        elif kind == "result":
            turns += 1
            pending = {}
            # The harness reports per-model usage for the turn and a running session total.
            since = ev.get("model_usage_since_last_result")
            if not isinstance(since, dict):
                since, models = ev.get("modelUsage") or {}, {}
            for model, u in since.items():
                add(model, {"input": u.get("inputTokens", 0), "cache_read": u.get("cacheReadInputTokens", 0),
                            "cache_write": u.get("cacheCreationInputTokens", 0), "output": u.get("outputTokens", 0),
                            "reasoning": u.get("thinkingTokens", 0)})
            if ev.get("total_cost_usd") is not None:
                cost = max(cost or 0.0, float(ev["total_cost_usd"]))
            api_ms = max(api_ms, int(ev.get("duration_api_ms") or 0))

    # A turn cut off before its result event (a kill at the ceiling) only leaves per-message
    # records, whose output count is the streaming start value: a lower bound.
    for msg in pending.values():
        u = msg.get("usage") or {}
        add(msg.get("model") or "unknown", {
            "input": u.get("input_tokens", 0), "cache_read": u.get("cache_read_input_tokens", 0),
            "cache_write": u.get("cache_creation_input_tokens", 0), "output": u.get("output_tokens", 0)})
    return {"source": "claude-code stream-json", "models": models, "cost_usd_reported": cost,
            "api_seconds": round(api_ms / 1000, 1) if api_ms else None, "turns": turns,
            "tool_seconds": round(_union_seconds(intervals), 1), "complete": not pending}


def _codex(events: list[dict]) -> dict:
    threads: dict[str, dict] = {}
    intervals: list[tuple[float, float]] = []
    started: dict[str, float] = {}
    turns, complete = 0, True
    for ev in events:
        method, params = ev.get("method"), ev.get("params") or {}
        if method == "thread/tokenUsage/updated":
            threads[params.get("threadId")] = (params.get("tokenUsage") or {}).get("total") or {}
        elif method == "turn/completed":
            turns += 1
            complete = (params.get("turn") or {}).get("status") == "completed"
        elif method in ("item/started", "item/completed"):
            item = params.get("item") or {}
            if item.get("type") not in ("commandExecution", "mcpToolCall", "webSearch"):
                continue
            if item.get("startedAtMs") and item.get("completedAtMs"):
                intervals.append((item["startedAtMs"] / 1000, item["completedAtMs"] / 1000))
            elif ev.get("observed_at"):
                t = _epoch(ev["observed_at"])
                if method == "item/started":
                    started[item.get("id")] = t
                elif item.get("id") in started:
                    intervals.append((started.pop(item["id"]), t))
    total = dict.fromkeys(CLASSES, 0)
    for u in threads.values():
        cached = u.get("cachedInputTokens", 0)
        total["input"] += u.get("inputTokens", 0) - cached      # Codex counts cached tokens inside input
        total["cache_read"] += cached
        total["cache_write"] += u.get("cacheWriteInputTokens", 0)
        total["output"] += u.get("outputTokens", 0)
        total["reasoning"] += u.get("reasoningOutputTokens", 0)
    return {"source": "codex app-server", "models": {"unknown": total} if threads else {},
            "cost_usd_reported": None, "api_seconds": None, "turns": turns,
            "tool_seconds": round(_union_seconds(intervals), 1), "complete": complete}


def measure(path: Path) -> dict:
    events = []
    for line in path.read_text(errors="replace").splitlines():
        if line.startswith("{"):
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if isinstance(ev, dict):
                events.append(ev)
    if any(ev.get("type") == "result" or (ev.get("type") == "assistant" and "message" in ev) for ev in events):
        out = _claude(events)
    elif any(str(ev.get("method", "")).startswith(("thread/", "turn/", "item/")) for ev in events):
        out = _codex(events)
    else:
        return {"source": "unknown", "models": {}, "tokens": None, "cost_usd_reported": None,
                "api_seconds": None, "turns": None, "tool_seconds": None, "complete": None}
    if not out["models"]:
        out["tokens"] = None
        return out
    tokens = {name: sum(m[name] for m in out["models"].values()) for name in CLASSES}
    # `reasoning` is part of `output`, so it stays out of the total.
    tokens["total"] = sum(tokens[name] for name in ("input", "cache_read", "cache_write", "output"))
    out["tokens"] = tokens
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(json.dumps(measure(Path(sys.argv[1])), indent=2))
