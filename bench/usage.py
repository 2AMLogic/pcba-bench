"""Measure a run from its transcript: tokens by class and model, harness-reported cost, time in tools (PROTOCOL.md §4).

    python3 bench/usage.py path/to/transcript.jsonl [--model MODEL_ID]

MCP tool calls are counted per server from the harness's own tool-call records
(`mcp_calls`): Claude Code names them `mcp__<server>__<tool>`, Codex reports
`mcpToolCall` / `mcp_tool_call` items, and a Codex session rollout records each one
as an `mcp_call` response item. A format that doesn't carry the count in a known
shape returns `mcp_calls: None` (not measured), never a guessed zero.

Token classes are normalized across harnesses:

    input        prompt tokens billed at the full input rate (not served from cache)
    cache_read   prompt tokens served from the provider's cache
    cache_write  prompt tokens written to the cache
    output       generated tokens, reasoning included
    reasoning    the part of `output` spent on reasoning, where the harness reports it

Known formats:
  - Claude Code `--output-format stream-json` logs
  - Codex app-server notification logs (including `driver/session` model metadata)
  - Codex CLI native session rollout logs (`~/.codex/sessions/*/*/*/*.jsonl`)
  - Codex CLI `codex exec --json` logs
  - OpenCode `opencode run --format json` streams and `opencode export` JSON files

Anything else returns `source: unknown` with no figures; `bench/finish` then records what the
operator declares, marked as declared.
"""

from __future__ import annotations

import argparse
import json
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


def _add_usage(models: dict[str, dict], model: str, counts: dict) -> None:
    bucket = models.setdefault(model, dict.fromkeys(CLASSES, 0))
    for name in CLASSES:
        bucket[name] += int(counts.get(name) or 0)


def _mcp_counts(servers) -> dict:
    """`{"total": n, "by_server": {server: n}}` from one entry per distinct MCP call."""
    by_server: dict[str, int] = {}
    for server in servers:
        by_server[server] = by_server.get(server, 0) + 1
    return {"total": sum(by_server.values()), "by_server": dict(sorted(by_server.items()))}


def _claude_mcp_server(name) -> str | None:
    """Claude Code exposes an MCP tool as `mcp__<server>__<tool>`."""
    parts = str(name or "").split("__")
    return parts[1] if len(parts) >= 3 and parts[0] == "mcp" and parts[1] else None


def _claude(events: list[dict], default_model: str | None = None) -> dict:
    models: dict[str, dict] = {}
    cost = None
    api_ms = 0
    turns = 0
    pending: dict[str, dict] = {}      # assistant messages since the last result event
    open_tools: dict[str, float] = {}
    intervals: list[tuple[float, float]] = []
    mcp: dict[str, str] = {}          # tool_use id -> MCP server (subagent calls included)
    last_t = None

    for ev in events:
        if ev.get("timestamp"):
            last_t = _epoch(ev["timestamp"])
        kind = ev.get("type")
        if kind == "assistant":
            msg = ev.get("message") or {}
            if msg.get("id"):
                pending[msg["id"]] = msg
            for block in msg.get("content") or []:
                if not isinstance(block, dict) or block.get("type") != "tool_use":
                    continue
                # The same message is logged once per content block: the block id is the key.
                server = _claude_mcp_server(block.get("name"))
                if server and block.get("id"):
                    mcp[block["id"]] = server
                if not ev.get("parent_tool_use_id") and last_t is not None:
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
                _add_usage(models, model, {
                    "input": u.get("inputTokens", 0),
                    "cache_read": u.get("cacheReadInputTokens", 0),
                    "cache_write": u.get("cacheCreationInputTokens", 0),
                    "output": u.get("outputTokens", 0),
                    "reasoning": u.get("thinkingTokens", 0),
                })
            if ev.get("total_cost_usd") is not None:
                cost = max(cost or 0.0, float(ev["total_cost_usd"]))
            api_ms = max(api_ms, int(ev.get("duration_api_ms") or 0))

    # A turn cut off before its result event (a kill at the ceiling) only leaves per-message
    # records, whose output count is the streaming start value: a lower bound.
    for msg in pending.values():
        u = msg.get("usage") or {}
        _add_usage(models, msg.get("model") or default_model or "unknown", {
            "input": u.get("input_tokens", 0),
            "cache_read": u.get("cache_read_input_tokens", 0),
            "cache_write": u.get("cache_creation_input_tokens", 0),
            "output": u.get("output_tokens", 0),
        })
    return {"source": "claude-code stream-json", "models": models, "cost_usd_reported": cost,
            "api_seconds": round(api_ms / 1000, 1) if api_ms else None, "turns": turns,
            "tool_seconds": round(_union_seconds(intervals), 1), "complete": not pending,
            "mcp_calls": _mcp_counts(mcp.values())}


def _codex(events: list[dict], default_model: str | None = None) -> dict:
    threads: dict[str | None, dict] = {}
    thread_models: dict[str, str] = {}
    session_model: str | None = None
    intervals: list[tuple[float, float]] = []
    started: dict[str, float] = {}
    mcp: dict[str, str] = {}          # item id -> MCP server
    turns, complete = 0, True

    for ev in events:
        method, params = ev.get("method"), ev.get("params") or {}
        if method == "driver/session":
            m = params.get("model")
            tid = params.get("thread_id") or params.get("threadId")
            if isinstance(m, str) and m.strip():
                session_model = m.strip()
                if tid:
                    thread_models[tid] = session_model
        elif method == "thread/started":
            thread = params.get("thread") or {}
            tid = thread.get("id") or params.get("threadId")
            m = thread.get("model") or params.get("model")
            if tid and isinstance(m, str) and m.strip():
                thread_models[tid] = m.strip()
        elif method == "turn/started":
            tid = params.get("threadId")
            turn = params.get("turn") or {}
            m = turn.get("model") or params.get("model")
            if tid and isinstance(m, str) and m.strip():
                thread_models[tid] = m.strip()
        elif method == "thread/tokenUsage/updated":
            threads[params.get("threadId")] = (params.get("tokenUsage") or {}).get("total") or {}
        elif method == "turn/completed":
            turns += 1
            complete = (params.get("turn") or {}).get("status") == "completed"
        elif method in ("item/started", "item/completed"):
            item = params.get("item") or {}
            if item.get("type") == "mcpToolCall" and item.get("id"):
                mcp[item["id"]] = item.get("server") or "unknown"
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

    models: dict[str, dict] = {}
    for tid, u in threads.items():
        model = (thread_models.get(tid) if tid else None) or session_model or default_model or "unknown"
        cached = int(u.get("cachedInputTokens") or 0)
        _add_usage(models, model, {
            # Codex counts cached tokens inside inputTokens.
            "input": max(0, int(u.get("inputTokens") or 0) - cached),
            "cache_read": cached,
            "cache_write": int(u.get("cacheWriteInputTokens") or 0),
            "output": int(u.get("outputTokens") or 0),
            "reasoning": int(u.get("reasoningOutputTokens") or 0),
        })
    return {"source": "codex app-server", "models": models,
            "cost_usd_reported": None, "api_seconds": None, "turns": turns,
            "tool_seconds": round(_union_seconds(intervals), 1), "complete": complete,
            "mcp_calls": _mcp_counts(mcp.values())}


def _codex_rollout(events: list[dict], default_model: str | None = None) -> dict:
    """Native Codex CLI rollout session logs (`~/.codex/sessions/*/*/*/*.jsonl`)."""
    models: dict[str, dict] = {}
    current_model: str | None = default_model
    prev_total: dict[str, int] | None = None
    open_tools: dict[str, float] = {}
    intervals: list[tuple[float, float]] = []
    turns = 0
    turn_contexts = 0
    in_turn = False
    aborted = False
    mcp: list[str] = []               # one entry per `mcp_call` response item

    def norm(u: dict) -> dict[str, int]:
        cached = int(u.get("cached_input_tokens") or 0)
        return {
            "input": max(0, int(u.get("input_tokens") or 0) - cached),
            "cache_read": cached,
            "cache_write": int(u.get("cache_write_input_tokens") or u.get("cache_creation_input_tokens") or 0),
            "output": int(u.get("output_tokens") or 0),
            "reasoning": int(u.get("reasoning_output_tokens") or 0),
        }

    for ev in events:
        kind = ev.get("type")
        payload = ev.get("payload")
        if not isinstance(payload, dict):
            continue
        t = _epoch(ev["timestamp"]) if ev.get("timestamp") else None
        if kind == "session_meta":
            if isinstance(payload.get("model"), str) and payload["model"].strip():
                current_model = payload["model"].strip()
        elif kind == "turn_context":
            turn_contexts += 1
            if isinstance(payload.get("model"), str) and payload["model"].strip():
                current_model = payload["model"].strip()
        elif kind == "event_msg":
            ptype = payload.get("type")
            if ptype == "token_count":
                info = payload.get("info")
                if not isinstance(info, dict):
                    continue
                tot = info.get("total_token_usage")
                last = info.get("last_token_usage")
                model = current_model or default_model or "unknown"
                if isinstance(tot, dict):
                    curr = norm(tot)
                    if prev_total is None:
                        _add_usage(models, model, curr)
                        prev_total = curr
                    elif curr != prev_total:
                        delta = {k: max(0, curr[k] - prev_total[k]) for k in CLASSES}
                        if any(delta.values()):
                            _add_usage(models, model, delta)
                        prev_total = curr
                elif isinstance(last, dict):
                    _add_usage(models, model, norm(last))
            elif ptype in ("task_started", "turn_started"):
                in_turn = True
                aborted = False
            elif ptype in ("task_complete", "turn_complete"):
                turns += 1
                in_turn = False
                aborted = False
            elif ptype == "turn_aborted":
                in_turn = False
                aborted = True
        elif kind == "response_item":
            if payload.get("type") == "mcp_call":
                mcp.append(str(payload.get("server") or "unknown"))
            if t is None:
                continue
            ptype = payload.get("type")
            call_id = payload.get("call_id")
            if ptype in ("function_call", "custom_tool_call", "local_shell_call") and call_id:
                open_tools[call_id] = t
            elif ptype in ("function_call_output", "custom_tool_call_output", "local_shell_call_output") and call_id:
                began = open_tools.pop(call_id, None)
                if began is not None and t >= began:
                    intervals.append((began, t))

    return {"source": "codex session", "models": models, "cost_usd_reported": None,
            "api_seconds": None, "turns": turns or turn_contexts,
            "tool_seconds": round(_union_seconds(intervals), 1), "complete": not in_turn and not aborted,
            "mcp_calls": _mcp_counts(mcp)}


def _codex_exec(events: list[dict], default_model: str | None = None) -> dict:
    """`codex exec --json` streaming logs."""
    models: dict[str, dict] = {}
    current_model: str | None = default_model
    open_tools: dict[str, float] = {}
    intervals: list[tuple[float, float]] = []
    mcp: dict[str, str] = {}          # item id -> MCP server
    turns = 0
    in_turn = False

    for ev in events:
        kind = ev.get("type")
        stamp = ev.get("timestamp") or ev.get("observed_at")
        t = _epoch(stamp) if isinstance(stamp, str) else None
        if kind == "thread.started" and isinstance(ev.get("model"), str):
            current_model = ev["model"].strip() or current_model
        elif kind == "turn.started":
            in_turn = True
            if isinstance(ev.get("model"), str):
                current_model = ev["model"].strip() or current_model
        elif kind == "turn.completed":
            turns += 1
            in_turn = False
            u = ev.get("usage")
            if isinstance(u, dict):
                cached = int(u.get("cached_input_tokens") or 0)
                _add_usage(models, ev.get("model") or current_model or default_model or "unknown", {
                    "input": max(0, int(u.get("input_tokens") or 0) - cached),
                    "cache_read": cached,
                    "cache_write": int(u.get("cache_write_input_tokens") or 0),
                    "output": int(u.get("output_tokens") or 0),
                    "reasoning": int(u.get("reasoning_output_tokens") or 0),
                })
        elif kind in ("item.started", "item.completed"):
            item = ev.get("item") or {}
            if item.get("type") == "mcp_tool_call" and item.get("id"):
                mcp[item["id"]] = item.get("server") or "unknown"
            if t is None or item.get("type") not in ("command_execution", "mcp_tool_call", "web_search"):
                continue
            iid = item.get("id")
            if kind == "item.started" and iid:
                open_tools[iid] = t
            elif kind == "item.completed" and iid in open_tools:
                began = open_tools.pop(iid)
                if t >= began:
                    intervals.append((began, t))

    return {"source": "codex exec", "models": models, "cost_usd_reported": None,
            "api_seconds": None, "turns": turns,
            "tool_seconds": round(_union_seconds(intervals), 1), "complete": not in_turn,
            "mcp_calls": _mcp_counts(mcp.values())}


def _opencode_tokens(tok: dict) -> dict[str, int]:
    cache = tok.get("cache") if isinstance(tok.get("cache"), dict) else {}
    raw_in = int(tok.get("input") or 0)
    raw_out = int(tok.get("output") or 0)
    reasoning = int(tok.get("reasoning") or 0)
    cache_read = int(cache.get("read") or 0)
    cache_write = int(cache.get("write") or 0)
    reported_total = tok.get("total")
    # OpenCode reports reasoning separately from text output unless `total` already omits adding it.
    if isinstance(reported_total, int) and raw_in + raw_out + cache_read + cache_write == reported_total:
        out_tokens = raw_out
    else:
        out_tokens = raw_out + reasoning
    return {
        "input": raw_in,
        "cache_read": cache_read,
        "cache_write": cache_write,
        "output": out_tokens,
        "reasoning": reasoning,
    }


def _opencode_tool_interval(part: dict) -> tuple[float, float] | None:
    if part.get("type") != "tool":
        return None
    state = part.get("state") if isinstance(part.get("state"), dict) else {}
    timing = state.get("time") if isinstance(state.get("time"), dict) else {}
    start, end = timing.get("start"), timing.get("end")
    if isinstance(start, (int, float)) and isinstance(end, (int, float)) and end >= start:
        return (start / 1000, end / 1000)
    return None


def _opencode_export(doc: dict, default_model: str | None = None) -> dict:
    """`opencode export <session-id>` JSON payload."""
    models: dict[str, dict] = {}
    intervals: list[tuple[float, float]] = []
    cost_sum = 0.0
    turns = 0
    complete = True

    for msg in doc.get("messages") or []:
        if not isinstance(msg, dict):
            continue
        info = msg.get("info") if isinstance(msg.get("info"), dict) else {}
        if info.get("role") != "assistant":
            continue
        for part in msg.get("parts") or []:
            if isinstance(part, dict):
                span = _opencode_tool_interval(part)
                if span is not None:
                    intervals.append(span)
        tok = info.get("tokens")
        if isinstance(tok, dict):
            counts = _opencode_tokens(tok)
            if any(counts.values()):
                model = info.get("modelID") or default_model or "unknown"
                _add_usage(models, model, counts)
        if isinstance(info.get("cost"), (int, float)):
            cost_sum += float(info["cost"])
        if info.get("finish"):
            turns += 1
        elif not info.get("error"):
            complete = False

    return {"source": "opencode export", "models": models,
            "cost_usd_reported": round(cost_sum, 6) if cost_sum > 0 else None,
            "api_seconds": None, "turns": turns,
            "tool_seconds": round(_union_seconds(intervals), 1), "complete": complete}


def _opencode_stream(events: list[dict], default_model: str | None = None) -> dict:
    """`opencode run --format json` JSONL event stream."""
    models: dict[str, dict] = {}
    intervals: list[tuple[float, float]] = []
    cost_sum = 0.0
    started_msgs: set[str] = set()
    finished_msgs: set[str] = set()
    turns = 0

    for ev in events:
        kind = ev.get("type")
        part = ev.get("part") if isinstance(ev.get("part"), dict) else {}
        mid = part.get("messageID")
        if kind == "step_start" and mid:
            started_msgs.add(mid)
        elif kind == "step_finish":
            if mid:
                finished_msgs.add(mid)
            turns += 1
            tok = part.get("tokens")
            if isinstance(tok, dict):
                counts = _opencode_tokens(tok)
                if any(counts.values()):
                    model = part.get("modelID") or ev.get("modelID") or default_model or "unknown"
                    _add_usage(models, model, counts)
            if isinstance(part.get("cost"), (int, float)):
                cost_sum += float(part["cost"])
        span = _opencode_tool_interval(part)
        if span is not None:
            intervals.append(span)

    complete = bool(finished_msgs) and started_msgs <= finished_msgs
    return {"source": "opencode stream-json", "models": models,
            "cost_usd_reported": round(cost_sum, 6) if cost_sum > 0 else None,
            "api_seconds": None, "turns": turns,
            "tool_seconds": round(_union_seconds(intervals), 1), "complete": complete}


def measure(path: Path, default_model: str | None = None) -> dict:
    raw = path.read_text(errors="replace")
    stripped = raw.lstrip()
    if stripped.startswith("{"):
        try:
            doc = json.loads(stripped)
        except ValueError:
            doc = None
        if isinstance(doc, dict) and isinstance(doc.get("messages"), list) and isinstance(doc.get("info"), dict):
            out = _opencode_export(doc, default_model=default_model)
            return _finalize(out)

    events = []
    for line in raw.splitlines():
        if line.startswith("{"):
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if isinstance(ev, dict):
                events.append(ev)

    if any(ev.get("type") == "result" or (ev.get("type") == "assistant" and "message" in ev) for ev in events):
        out = _claude(events, default_model=default_model)
    elif any(str(ev.get("method", "")).startswith(("thread/", "turn/", "item/")) for ev in events):
        out = _codex(events, default_model=default_model)
    elif any(ev.get("type") in ("session_meta", "turn_context", "event_msg", "response_item")
             and isinstance(ev.get("payload"), dict) for ev in events):
        out = _codex_rollout(events, default_model=default_model)
    elif any(ev.get("type") in ("thread.started", "turn.started", "turn.completed") for ev in events):
        out = _codex_exec(events, default_model=default_model)
    elif any(ev.get("type") in ("step_start", "step_finish", "tool_use")
             and isinstance(ev.get("part"), dict) and "sessionID" in ev for ev in events):
        out = _opencode_stream(events, default_model=default_model)
    else:
        return {"source": "unknown", "models": {}, "tokens": None, "cost_usd_reported": None,
                "api_seconds": None, "turns": None, "tool_seconds": None, "complete": None,
                "mcp_calls": None}
    return _finalize(out)


def _finalize(out: dict) -> dict:
    # OpenCode records don't name MCP tools separately, so their transcripts carry no count.
    out.setdefault("mcp_calls", None)
    if not out["models"]:
        out["tokens"] = None
        return out
    tokens = {name: sum(m[name] for m in out["models"].values()) for name in CLASSES}
    # `reasoning` is part of `output`, so it stays out of the total.
    tokens["total"] = sum(tokens[name] for name in ("input", "cache_read", "cache_write", "output"))
    out["tokens"] = tokens
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("transcript", type=Path)
    ap.add_argument("--model", help="fallback model ID when the transcript omits it")
    args = ap.parse_args()
    print(json.dumps(measure(args.transcript, default_model=args.model), indent=2))
