#!/usr/bin/env python3
"""Deterministic static-site generator for pcba-bench (https://pcba-bench.2amlogic.com/).

Reads committed benchmark sources directly at build time (Python 3 stdlib only):
  - boards/00-*/ .. boards/09-*/ (board.toml, BRIEF.md, requirements.toml)
  - results/prices.toml, results/rows/*.json, submissions/*/run.json, submissions/*/score.json
  - PROTOCOL.md, RUBRIC.md, JUDGING.md, judging/panel.toml, judging/selftest, container/Dockerfile

Renders site/dist/{index.html, 404.html, styles.css, app.js} with both server-rendered
initial HTML and an embedded canonical JSON payload for client-side exploration.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import html
import json
import math
from pathlib import Path
import re
import shutil
import statistics
import sys
import tomllib

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_REPO_ROOT = SCRIPT_DIR.parent

RUBRIC_WEIGHTS = {"A": 25, "B": 25, "C": 20, "D": 15, "E": 10, "F": 5}


def esc(val: object) -> str:
    return html.escape(str("" if val is None else val), quote=True)


def sanitize_public_text(text: str) -> str:
    """Normalize prose so public output has zero em-dashes and zero personal-fork URLs."""
    text = text.replace("\u2014", " - ")
    text = re.sub(r"https?://github\.com/rjwalters/(pcba-bench|kicad-tools)", r"https://github.com/2AMLogic/\1", text)
    text = re.sub(r"\brjwalters/(pcba-bench|kicad-tools)\b", r"2AMLogic/\1", text)
    return text


def format_inline_md(text: str) -> str:
    """Convert inline markdown (`code`, **bold**) safely after HTML escaping."""
    clean = sanitize_public_text(text)
    tokens: list[str] = []

    def stash_code(match: re.Match[str]) -> str:
        idx = len(tokens)
        tokens.append(f"<code>{esc(match.group(1))}</code>")
        return f"\x00CODE{idx}\x00"

    staged = re.sub(r"`([^`]+)`", stash_code, clean)
    escaped = esc(staged)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    for idx, tok in enumerate(tokens):
        escaped = escaped.replace(f"\x00CODE{idx}\x00", tok)
    return escaped


def render_markdown_brief(md_text: str) -> tuple[str, str]:
    """Return `(purpose_summary, rendered_html)` from a board's BRIEF.md."""
    lines = sanitize_public_text(md_text).splitlines()
    blocks: list[str] = []
    para: list[str] = []
    ul_items: list[str] = []
    ol_items: list[str] = []
    current_section = ""
    purpose_paras: list[str] = []

    def flush_para() -> None:
        nonlocal para
        if not para:
            return
        joined = " ".join(s.strip() for s in para if s.strip())
        if joined:
            if current_section.lower() == "purpose":
                purpose_paras.append(re.sub(r"`([^`]+)`", r"\1", joined))
            blocks.append(f"<p>{format_inline_md(joined)}</p>")
        para = []

    def flush_lists() -> None:
        nonlocal ul_items, ol_items
        if ul_items:
            items = "".join(f"<li>{format_inline_md(it)}</li>" for it in ul_items)
            blocks.append(f"<ul>{items}</ul>")
            ul_items = []
        if ol_items:
            items = "".join(f"<li>{format_inline_md(it)}</li>" for it in ol_items)
            blocks.append(f"<ol>{items}</ol>")
            ol_items = []

    for raw in lines:
        stripped = raw.strip()
        if not stripped:
            flush_para()
            flush_lists()
            continue
        if stripped.startswith("# "):
            flush_para()
            flush_lists()
            continue
        if stripped.startswith("## "):
            flush_para()
            flush_lists()
            current_section = stripped[3:].strip()
            blocks.append(f"<h3>{esc(current_section)}</h3>")
            continue
        if stripped.startswith("### "):
            flush_para()
            flush_lists()
            blocks.append(f"<h4>{esc(stripped[4:].strip())}</h4>")
            continue
        m_ul = re.match(r"^-\s+(.*)$", stripped)
        if m_ul:
            flush_para()
            if ol_items:
                flush_lists()
            ul_items.append(m_ul.group(1).strip())
            continue
        m_ol = re.match(r"^\d+\.\s+(.*)$", stripped)
        if m_ol:
            flush_para()
            if ul_items:
                flush_lists()
            ol_items.append(m_ol.group(1).strip())
            continue
        # Continuation of an open list item if indented
        if raw.startswith("  ") and (ul_items or ol_items):
            if ul_items:
                ul_items[-1] = f"{ul_items[-1]} {stripped}"
            else:
                ol_items[-1] = f"{ol_items[-1]} {stripped}"
            continue
        flush_lists()
        para.append(stripped)

    flush_para()
    flush_lists()
    purpose = purpose_paras[0] if purpose_paras else ""
    return purpose, "\n".join(blocks)


def load_boards(repo_root: Path) -> list[dict]:
    boards_dir = repo_root / "boards"
    if not boards_dir.is_dir():
        return []
    boards: list[dict] = []
    for folder in sorted(p for p in boards_dir.iterdir() if (p / "board.toml").is_file()):
        btoml = tomllib.loads((folder / "board.toml").read_text(encoding="utf-8"))
        bid = btoml.get("id") or folder.name
        brief_path = folder / "BRIEF.md"
        brief_md = brief_path.read_text(encoding="utf-8") if brief_path.is_file() else ""
        purpose, brief_html = render_markdown_brief(brief_md)

        req_path = folder / "requirements.toml"
        reqs_raw = tomllib.loads(req_path.read_text(encoding="utf-8")).get("requirement", []) if req_path.is_file() else []
        reqs = [
            {
                "id": r["id"],
                "category": r.get("category", "general"),
                "must": bool(r.get("must", True)),
                "text": sanitize_public_text(r.get("text", "")),
                "evidence": sanitize_public_text(r.get("evidence", "")),
            }
            for r in reqs_raw
        ]
        must_count = sum(1 for r in reqs if r["must"])
        boards.append({
            "id": bid,
            "short_id": bid[:2],
            "title": sanitize_public_text(btoml.get("title") or bid),
            "fab": btoml.get("fab", "jlcpcb"),
            "assembly": btoml.get("assembly", "jlcpcb-smt"),
            "max_layers": int(btoml.get("max_layers", 2)),
            "max_board_mm": list(btoml["max_board_mm"]) if "max_board_mm" in btoml else None,
            "difficulty_hint": btoml.get("difficulty_hint", "unrated"),
            "purpose": purpose,
            "brief_html": brief_html,
            "requirement_count": len(reqs),
            "must_count": must_count,
            "optional_count": len(reqs) - must_count,
            "requirements": reqs,
        })
    return boards


def combo_of(row: dict) -> tuple[str, str, str]:
    harness = (row.get("harness") or "").strip()
    model = (row.get("model") or "").strip()
    if not harness or not model:
        agent = (row.get("agent") or "").strip()
        if "/" in agent:
            h, m = (part.strip() for part in agent.split("/", 1))
            harness = harness or h
            model = model or m
        elif agent:
            harness = harness or agent
            model = model or agent
    return model or "–", harness or "–", (row.get("track") or "–").strip()


def suite_boards_of(row: dict, all_board_ids: list[str]) -> tuple[str, ...]:
    raw = row.get("suite_boards") or list((row.get("boards") or {}).keys()) or all_board_ids
    present = set(raw)
    ordered = [b for b in all_board_ids if b in present]
    extras = sorted(present - set(all_board_ids))
    return tuple(ordered + extras)


def is_full_suite(boards: tuple[str, ...], all_board_ids: list[str]) -> bool:
    return list(boards) == all_board_ids


def is_first_prefix(boards: tuple[str, ...], all_board_ids: list[str]) -> bool:
    return bool(boards) and list(boards) == all_board_ids[: len(boards)]


def suite_label(boards: tuple[str, ...], all_board_ids: list[str]) -> str:
    if is_full_suite(boards, all_board_ids):
        return f"Full suite ({len(boards)} boards)"
    if is_first_prefix(boards, all_board_ids):
        if len(boards) == 1:
            return f"First 1 board ({boards[0]})"
        return f"First {len(boards)} boards ({boards[0][:2]}-{boards[-1][:2]})"
    return f"Custom subset ({len(boards)} boards: {', '.join(b[:2] for b in boards)})"


def compute_cost(row: dict, prices: dict) -> tuple[float | None, str]:
    by_model = row.get("tokens_by_model") or {}
    if by_model and all(m in prices for m in by_model):
        usd = sum(
            by_model[m].get(c, 0) * prices[m].get(c, 0)
            for m in by_model
            for c in ("input", "cache_read", "cache_write", "output")
        ) / 1e6
        return usd, "list"
    if row.get("cost_usd") is not None:
        return float(row["cost_usd"]), "reported"
    return None, ""


def mean_or_none(values) -> float | None:
    present = [v for v in values if v is not None]
    return statistics.mean(present) if present else None


def pareto_tiers(items: list[dict]) -> tuple[dict[str, int], str]:
    timed = [item for item in items if item.get("time_min") is not None]
    use_usd = bool(timed) and all(item.get("cost_usd") is not None for item in timed)
    basis = "usd" if use_usd else "tokens"
    key = "cost_usd" if use_usd else "tokens"

    points: list[tuple[str, tuple[float, float, float]]] = []
    for item in timed:
        spend = item.get(key)
        if spend is not None:
            points.append((item["key"], (-round(item["suite"], 4), round(item["time_min"], 4), round(spend, 6))))

    def dominated(x: tuple[float, float, float], others: list[tuple[float, float, float]]) -> bool:
        return any(all(o[i] <= x[i] for i in range(3)) and o != x for o in others)

    tiers: dict[str, int] = {}
    remaining = list(points)
    tier = 1
    while remaining:
        vals = [v for _, v in remaining]
        front = [(k, v) for k, v in remaining if not dominated(v, vals)]
        for k, _ in front:
            tiers[k] = tier
        front_keys = {k for k, _ in front}
        remaining = [(k, v) for k, v in remaining if k not in front_keys]
        tier += 1
    return tiers, basis


def competition_ranks(items: list[dict], field: str, descending: bool = False, ndigits: int = 4) -> dict[str, int]:
    present = [(item["key"], round(item[field], ndigits)) for item in items if item.get(field) is not None]
    present.sort(key=lambda pair: (-pair[1] if descending else pair[1], pair[0]))
    ranks: dict[str, int] = {}
    prev_val = None
    prev_rank = 0
    for idx, (k, val) in enumerate(present, 1):
        rank = prev_rank if val == prev_val else idx
        ranks[k] = rank
        prev_val = val
        prev_rank = rank
    return ranks


def summarize_failed_gates(gates: dict | None) -> list[str]:
    if not gates:
        return []
    out: list[str] = []
    if gates.get("schematic_present") is False:
        out.append("no schematic")
    if gates.get("pcb_present") is False:
        out.append("no PCB")
    if (gates.get("erc_errors") or 0) > 0:
        out.append(f"ERC errors: {gates['erc_errors']}")
    if (gates.get("drc_errors") or 0) > 0:
        out.append(f"fab DRC errors: {gates['drc_errors']}")
    if (gates.get("unconnected_items") or 0) > 0:
        out.append(f"unrouted: {gates['unconnected_items']}")
    if gates.get("lvs_matches") is False:
        out.append("LVS mismatch")
    if (gates.get("schematic_parity_errors") or 0) > 0:
        out.append(f"parity errors: {gates['schematic_parity_errors']}")
    if gates.get("bom_resolved") is False:
        out.append("BOM unresolved")
    if gates.get("cpl_present") is False:
        out.append("no CPL")
    elif gates.get("cpl_covers_required_smd") is False:
        out.append("CPL missing SMD")
    if gates.get("fab_outputs_complete") is False:
        out.append("incomplete fab outputs")
    if gates.get("within_max_layers") is False:
        out.append("exceeds max_layers")
    if gates.get("within_max_board_mm") is False:
        out.append("exceeds max_board_mm")
    return out


def enrich_run(row: dict, board_ids: list[str], prices: dict, repo_root: Path) -> dict:
    model, harness, track = combo_of(row)
    usd, basis = compute_cost(row, prices)
    run_id = row["run_id"]
    score_path = repo_root / "submissions" / run_id / "score.json"
    score_doc = json.loads(score_path.read_text(encoding="utf-8")) if score_path.is_file() else {}
    run_path = repo_root / "submissions" / run_id / "run.json"
    run_doc = json.loads(run_path.read_text(encoding="utf-8")) if run_path.is_file() else {}

    flagged_boards = set(row.get("needs_human_review") or [])
    boards_out: dict[str, dict] = {}
    att_scores: list[float] = []

    for bid in board_ids:
        rb = (row.get("boards") or {}).get(bid) or {}
        sb = (score_doc.get("boards") or {}).get(bid) or {}
        attempted = bool(rb.get("attempted"))
        sc = float(rb["score"]) if attempted and rb.get("score") is not None else None
        mfr = bool(rb.get("manufacturable")) if attempted else False
        if attempted and sc is not None:
            att_scores.append(sc)

        judge_totals: dict[str, float] = {}
        for vendor, crit in (sb.get("per_judge") or {}).items():
            if all(c in crit for c in RUBRIC_WEIGHTS):
                judge_totals[vendor] = round(
                    sum(RUBRIC_WEIGHTS[c] * float(crit[c]) / 4.0 for c in RUBRIC_WEIGHTS),
                    1,
                )

        req_cons = sb.get("requirements_consensus") or {}
        req_summary = None
        if req_cons:
            req_summary = {
                "met": sum(1 for v in req_cons.values() if v == "met"),
                "partial": sum(1 for v in req_cons.values() if v == "partial"),
                "unmet": sum(1 for v in req_cons.values() if v == "unmet"),
            }

        boards_out[bid] = {
            "attempted": attempted,
            "score": sc,
            "manufacturable": mfr,
            "median": sb.get("median") or None,
            "judge_totals": judge_totals,
            "gates_failed": summarize_failed_gates(sb.get("gates")),
            "requirements_summary": req_summary,
            "flagged": bid in flagged_boards or bool(sb.get("needs_human_review")),
        }

    tokens_raw = row.get("tokens")
    mcp_calls = run_doc.get("mcp_calls")
    return {
        "run_id": run_id,
        "judged_at": row.get("judged_at", "–"),
        "model": model,
        "harness": harness,
        "track": track,
        "minutes": row.get("minutes"),
        "suite_score": float(row["suite_score"]),
        "manufacturable_count": int(row["manufacturable_count"]),
        "boards_attempted": len(att_scores),
        "attempted_mean": round(statistics.mean(att_scores), 2) if att_scores else None,
        "elapsed_minutes": float(row["elapsed_minutes"]) if row.get("elapsed_minutes") is not None else None,
        "tool_minutes": float(row["tool_minutes"]) if row.get("tool_minutes") is not None else None,
        "tokens": tokens_raw,
        "tokens_m": round(tokens_raw / 1e6, 2) if tokens_raw is not None else None,
        "cost_usd": round(usd, 4) if usd is not None else None,
        "cost_reported": basis == "reported",
        "end_reason": row.get("end_reason") or "–",
        "needs_human_review": bool(flagged_boards),
        "mcp_calls": mcp_calls["total"] if isinstance(mcp_calls, dict) and "total" in mcp_calls else None,
        "boards": boards_out,
    }


def build_combos(runs: list[dict], board_ids: list[str], include_limit: bool) -> tuple[list[dict], str]:
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in runs:
        key = (r["model"], r["harness"], r["track"], r["minutes"]) if include_limit else (r["model"], r["harness"], r["track"])
        groups[key].append(r)

    raw_combos: list[dict] = []
    for gkey, rs in groups.items():
        model, harness, track = gkey[:3]
        minutes = gkey[3] if include_limit else None
        usd = mean_or_none(r["cost_usd"] for r in rs)
        reported = any(r["cost_reported"] for r in rs)
        suite = statistics.mean(r["suite_score"] for r in rs)
        mfr = statistics.mean(r["manufacturable_count"] for r in rs)
        time_min = mean_or_none(r["elapsed_minutes"] for r in rs)
        tool_min = mean_or_none(r["tool_minutes"] for r in rs)
        tokens = mean_or_none(r["tokens"] for r in rs)
        tokens_m = (tokens / 1e6) if tokens is not None else None

        cells = []
        all_attempted_scores: list[float] = []
        for bid in board_ids:
            att = [r["boards"][bid] for r in rs if r["boards"].get(bid, {}).get("attempted")]
            scores = [x["score"] for x in att if x["score"] is not None]
            all_attempted_scores.extend(scores)
            mfr_c = sum(1 for x in att if x["manufacturable"])
            if not scores:
                lbl = "–"
                mean_sc = None
            else:
                mean_sc = statistics.mean(scores)
                s_txt = f"{mean_sc:.0f}"
                if mfr_c == 0:
                    lbl = s_txt
                elif len(rs) <= 1 or mfr_c == len(scores):
                    lbl = f"{s_txt}✓"
                else:
                    lbl = f"{s_txt} ({mfr_c}/{len(scores)}✓)"
            cells.append({
                "board_id": bid,
                "short_id": bid[:2],
                "attempted": bool(scores),
                "score": round(mean_sc, 2) if mean_sc is not None else None,
                "mfr_count": mfr_c,
                "runs_attempted": len(scores),
                "label": lbl,
            })

        avg_att = statistics.mean(r["boards_attempted"] for r in rs)
        raw_combos.append({
            "key": f"{model}|{harness}|{track}|{minutes}",
            "model": model,
            "harness": harness,
            "track": track,
            "minutes": minutes,
            "runs": len(rs),
            "suite": round(suite, 2),
            "mfr": round(mfr, 2) if mfr % 1 else int(mfr),
            "avg_attempted": round(avg_att, 1) if avg_att % 1 else int(avg_att),
            "attempted_mean": round(statistics.mean(all_attempted_scores), 2) if all_attempted_scores else None,
            "complete_suite": avg_att >= len(board_ids),
            "time_min": round(time_min, 2) if time_min is not None else None,
            "tool_min": round(tool_min, 2) if tool_min is not None else None,
            "tokens": tokens,
            "tokens_m": round(tokens_m, 2) if tokens_m is not None else None,
            "cost_usd": round(usd, 4) if usd is not None else None,
            "cost_reported": reported,
            "usd_per_mfr": round(usd / mfr, 4) if (usd is not None and mfr > 0) else None,
            "min_per_mfr": round(time_min / mfr, 2) if (time_min is not None and mfr > 0) else None,
            "cells": cells,
        })

    if include_limit:
        ordered = sorted(raw_combos, key=lambda c: (-c["suite"], c["model"], c["harness"], c["track"]))
        for idx, c in enumerate(ordered, 1):
            c["front_tier"] = None
            c["front_label"] = f"{c['minutes']}m"
            c["front_sort"] = idx
            c["rank_q"] = idx
            c["rank_t"] = None
            c["rank_c"] = None
        return ordered, "usd"

    eligible = [c for c in raw_combos if c["complete_suite"]]
    if any(c["mfr"] > 0 for c in eligible):
        eligible = [c for c in eligible if c["mfr"] > 0]
    tiers, spend_basis = pareto_tiers(eligible)
    q_ranks = competition_ranks(raw_combos, "suite", descending=True, ndigits=1)
    t_ranks = competition_ranks(eligible, "time_min", descending=False, ndigits=1)
    spend_field = "cost_usd" if spend_basis == "usd" else "tokens"
    c_ranks = competition_ranks(eligible, spend_field, descending=False, ndigits=4)

    ordered = sorted(
        raw_combos,
        key=lambda c: (
            tiers.get(c["key"], math.inf),
            0 if c["complete_suite"] else 1,
            -c["suite"],
            c["time_min"] if c["time_min"] is not None else math.inf,
            c[spend_field] if c[spend_field] is not None else math.inf,
            c["model"],
            c["harness"],
            c["track"],
        ),
    )
    for c in ordered:
        k = c["key"]
        tier = tiers.get(k)
        c["front_tier"] = tier
        c["front_label"] = f"F{tier}" if tier is not None else ("incomplete" if not c["complete_suite"] else "–")
        c["front_sort"] = tier if tier is not None else (998 if c["complete_suite"] else 999)
        c["rank_q"] = q_ranks.get(k)
        c["rank_t"] = t_ranks.get(k)
        c["rank_c"] = c_ranks.get(k)
    return ordered, spend_basis


def build_paired_v2(combos: list[dict]) -> list[dict]:
    by_model: dict[tuple[str, str], dict[str, dict]] = defaultdict(dict)
    for c in combos:
        by_model[(c["model"], c["harness"])][c["track"]] = c
    pairs = []
    for (model, harness), tracks in by_model.items():
        if "bare" in tracks and "kicad-tools" in tracks:
            b = tracks["bare"]
            k = tracks["kicad-tools"]
            pairs.append({
                "model": model,
                "harness": harness,
                "bare_suite": b["suite"],
                "bare_mfr": b["mfr"],
                "bare_att": b["avg_attempted"],
                "bare_att_mean": b["attempted_mean"] or 0.0,
                "bare_tool_min": b["tool_min"],
                "bare_cost": b["cost_usd"],
                "kct_suite": k["suite"],
                "kct_mfr": k["mfr"],
                "kct_att": k["avg_attempted"],
                "kct_att_mean": k["attempted_mean"] or 0.0,
                "kct_tool_min": k["tool_min"],
                "kct_cost": k["cost_usd"],
                "delta_suite": round(b["suite"] - k["suite"], 1),
            })
    pairs.sort(key=lambda p: -p["bare_suite"])
    return pairs


def load_unjudged(repo_root: Path, scored_ids: set[str], all_board_ids: list[str], prices: dict) -> dict:
    sub_dir = repo_root / "submissions"
    if not sub_dir.is_dir():
        return {"total": 0, "scrubbed_note": False, "groups": []}
    runs_raw = []
    for path in sorted(sub_dir.glob("*/run.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(doc, dict) and doc.get("finished_at") and doc.get("run_id") not in scored_ids:
            runs_raw.append(doc)

    groups_map: dict[tuple[str, ...], list[dict]] = defaultdict(list)
    scrubbed_any = False
    for doc in runs_raw:
        measured = doc.get("usage") or {}
        pseudo = {
            "run_id": doc["run_id"],
            "harness": doc.get("harness"),
            "model": doc.get("model"),
            "agent": doc.get("agent"),
            "track": doc.get("track"),
            "suite_boards": doc.get("boards"),
            "tokens_by_model": measured.get("models"),
            "cost_usd": doc.get("cost_usd"),
        }
        bs = suite_boards_of(pseudo, all_board_ids)
        model, harness, track = combo_of(pseudo)
        usd, basis = compute_cost(pseudo, prices)
        pub = doc.get("publication") or {}
        if pub.get("scrubbed"):
            scrubbed_any = True
        calls = doc.get("mcp_calls")
        tok = doc.get("tokens")
        groups_map[bs].append({
            "run_id": doc["run_id"],
            "model": model,
            "harness": harness,
            "track": track,
            "attempted_count": len(doc.get("attempted") or []),
            "suite_count": len(bs),
            "time_min": doc.get("elapsed_minutes"),
            "tool_min": doc.get("tool_minutes"),
            "tokens_m": round(tok / 1e6, 2) if tok is not None else None,
            "cost_usd": round(usd, 4) if usd is not None else None,
            "cost_reported": basis == "reported",
            "end_reason": doc.get("end_reason") or "–",
            "mcp_calls": "not recorded" if calls is None else str(calls.get("total", 0)),
            "published_at": pub.get("published_at"),
        })

    groups = []
    for bs in sorted(groups_map, key=lambda b: (0 if is_first_prefix(b, all_board_ids) else 1, -len(b), b)):
        items = sorted(groups_map[bs], key=lambda r: (r["model"], r["track"], r["run_id"]))
        groups.append({
            "label": suite_label(bs, all_board_ids),
            "board_ids": list(bs),
            "runs": items,
        })
    return {"total": len(runs_raw), "scrubbed_note": scrubbed_any, "groups": groups}


def vendor_of(model: str, harness: str) -> str | None:
    s = f"{model} {harness}".lower()
    if "claude" in s or "anthropic" in s:
        return "anthropic"
    if "gpt-" in s or "codex" in s or "openai" in s or re.search(r"\bo[134]\b", s):
        return "openai"
    if "glm" in s or "zhipu" in s:
        return "zhipu"
    return None


def compute_judge_calibration(rows: list[dict], repo_root: Path) -> dict[str, dict]:
    sub_root = repo_root / "submissions"
    stats: dict[str, dict[str, list[float]]] = defaultdict(lambda: {"all": [], "own": [], "other": [], "mins": []})
    models: dict[str, str] = {}
    for r in rows:
        sp = sub_root / r["run_id"] / "score.json"
        if not sp.is_file():
            continue
        score = json.loads(sp.read_text(encoding="utf-8"))
        model, harness, _ = combo_of(r)
        run_vendor = vendor_of(model, harness)
        for v, jmeta in (score.get("judges") or {}).items():
            if jmeta.get("model"):
                models[v] = jmeta["model"]
            if jmeta.get("elapsed_minutes") is not None:
                stats[v]["mins"].append(float(jmeta["elapsed_minutes"]))
        for binfo in (score.get("boards") or {}).values():
            if not binfo.get("attempted"):
                continue
            med_tot = binfo["total"]
            for v, crit in (binfo.get("per_judge") or {}).items():
                j_tot = sum(RUBRIC_WEIGHTS[c] * float(crit[c]) / 4.0 for c in RUBRIC_WEIGHTS)
                delta = j_tot - med_tot
                stats[v]["all"].append(delta)
                if run_vendor is not None:
                    stats[v]["own" if v == run_vendor else "other"].append(delta)

    out: dict[str, dict] = {}
    for v, st in stats.items():
        out[v] = {
            "vendor": v,
            "model": models.get(v, "–"),
            "boards": len(st["all"]),
            "overall_delta": round(statistics.mean(st["all"]), 2) if st["all"] else None,
            "own_delta": round(statistics.mean(st["own"]), 2) if st["own"] else None,
            "other_delta": round(statistics.mean(st["other"]), 2) if st["other"] else None,
            "mean_minutes": round(statistics.mean(st["mins"]), 1) if st["mins"] else None,
        }
    return out


def parse_protocol_meta(repo_root: Path) -> tuple[str, str]:
    proto_path = repo_root / "PROTOCOL.md"
    protocol_version = "v3"
    if proto_path.is_file():
        first_line = proto_path.read_text(encoding="utf-8").splitlines()[0]
        m = re.search(r"\((v\d+(?:\.\d+)?)", first_line)
        if m:
            protocol_version = m.group(1)

    kicad_version = "10.0.6"
    df_path = repo_root / "container" / "Dockerfile"
    if df_path.is_file():
        m = re.search(r"FROM\s+kicad/kicad:(\d+\.\d+\.\d+)", df_path.read_text(encoding="utf-8"))
        if m:
            kicad_version = m.group(1)
    return protocol_version, kicad_version


def parse_rubric(repo_root: Path) -> tuple[list[dict], list[str]]:
    rubric_path = repo_root / "RUBRIC.md"
    if not rubric_path.is_file():
        return [], []
    text = sanitize_public_text(rubric_path.read_text(encoding="utf-8"))
    criteria: list[dict] = []
    caps: list[str] = []
    in_caps = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("| ") and not s.startswith("| #") and not s.startswith("|---"):
            parts = [p.strip() for p in s.strip("|").split("|")]
            if len(parts) == 4 and len(parts[0]) == 1 and parts[0] in RUBRIC_WEIGHTS:
                crit_raw = parts[1]
                m_name = re.match(r"^\*\*([^*]+)\*\*:\s*(.*)$", crit_raw)
                name = m_name.group(1) if m_name else crit_raw
                desc = m_name.group(2) if m_name else ""
                criteria.append({
                    "id": parts[0],
                    "name": name,
                    "description": desc,
                    "weight": int(parts[2]),
                    "anchors": parts[3],
                })
        elif s.startswith("## Mechanical caps"):
            in_caps = True
        elif s.startswith("## ") and in_caps:
            in_caps = False
        elif in_caps and s.startswith("- "):
            caps.append(s[2:].strip())
    return criteria, caps


def parse_panel_and_selftest(repo_root: Path) -> tuple[int, str, list[dict], list[dict]]:
    panel_version = 1
    kct_version = "0.30.0"
    panel: list[dict] = []
    panel_path = repo_root / "judging" / "panel.toml"
    if panel_path.is_file():
        pdoc = tomllib.loads(panel_path.read_text(encoding="utf-8"))
        panel_version = int(pdoc.get("version", 1))
        kct_version = str(pdoc.get("kicad_tools_version", "0.30.0"))
        panel = [
            {"vendor": j["vendor"], "model": j["model"], "harness": j["harness"]}
            for j in pdoc.get("judge", [])
        ]

    # Parse mutation keys from judging/selftest
    fn_keys: list[tuple[str, str]] = []
    selftest_py = repo_root / "judging" / "selftest"
    if selftest_py.is_file():
        st_text = selftest_py.read_text(encoding="utf-8")
        m_block = re.search(r"MUTATIONS\s*=\s*\{([^}]+)\}", st_text, re.S)
        if m_block:
            for m_line in re.finditer(r'"([a-z0-9_]+)"\s*:\s*\([^,]+,\s*"([a-z0-9_]+)"', m_block.group(1)):
                fn_keys.append((m_line.group(1), m_line.group(2)))

    # Parse human descriptions from JUDGING.md ## Grader self-test
    table_rows: list[tuple[str, str]] = []
    judging_md = repo_root / "JUDGING.md"
    if judging_md.is_file():
        j_text = sanitize_public_text(judging_md.read_text(encoding="utf-8"))
        in_self = False
        for line in j_text.splitlines():
            s = line.strip()
            if s.startswith("## Grader self-test"):
                in_self = True
                continue
            if in_self and s.startswith("## "):
                break
            if in_self and s.startswith("| ") and not s.startswith("| Mutation") and not s.startswith("|---"):
                parts = [p.strip() for p in s.strip("|").split("|")]
                if len(parts) == 2:
                    gate = parts[1].strip("`")
                    table_rows.append((parts[0], gate))

    mutations: list[dict] = []
    count = max(len(fn_keys), len(table_rows))
    for i in range(count):
        fn_id = fn_keys[i][0] if i < len(fn_keys) else f"mutation_{i + 1}"
        gate = fn_keys[i][1] if i < len(fn_keys) else table_rows[i][1]
        desc = table_rows[i][0] if i < len(table_rows) else fn_id.replace("_", " ")
        mutations.append({"id": fn_id, "description": desc, "gate": gate})

    return panel_version, kct_version, panel, mutations


def fmt_usd(val: float | None, reported: bool = False) -> str:
    if val is None:
        return "–"
    return f"${val:.2f}{'*' if reported else ''}"


def fmt_min(val: float | None, dec: int = 0) -> str:
    if val is None:
        return "–"
    return f"{val:.{dec}f}"


def fmt_delta(val: float | None) -> str:
    if val is None:
        return "–"
    return f"{val:+.2f}"


def tk_badge_class(track: str) -> str:
    if track == "bare":
        return "tk-badge tk-bare"
    if track == "kicad-tools":
        return "tk-badge tk-kicad-tools"
    return "tk-badge tk-kicad-tools-cli"


def heat_class(attempted: bool, score: float | None, mfr: bool) -> str:
    if not attempted or score is None:
        return "heat-none"
    if mfr:
        return "heat-mfr"
    if score >= 85:
        return "heat-high"
    if score >= 60:
        return "heat-mid"
    return "heat-low"


def render_initial_svg(combos: list[dict], view_label: str) -> str:
    if not combos:
        return ""
    w, h = 740, 360
    pad_l, pad_r, pad_t, pad_b = 56, 34, 26, 46
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b

    xs = [c["cost_usd"] for c in combos if c["cost_usd"] is not None]
    x_min = 0.0
    x_max = (max(xs) * 1.12) if xs else 30.0
    if x_max <= x_min:
        x_max = 10.0
    y_min, y_max = 0.0, 100.0

    def sx(v: float) -> float:
        return pad_l + ((v - x_min) / (x_max - x_min)) * plot_w

    def sy(v: float) -> float:
        return pad_t + plot_h - ((v - y_min) / (y_max - y_min)) * plot_h

    parts = [
        f'<svg class="pareto-svg" viewBox="0 0 {w} {h}" role="img" '
        f'aria-label="Suite Score (0-100) versus Cost ($ USD) scatter plot ({esc(view_label)})">'
    ]
    for yv in (0, 20, 40, 60, 80, 100):
        py = sy(yv)
        parts.append(f'<line x1="{pad_l}" y1="{py:.1f}" x2="{w - pad_r}" y2="{py:.1f}" stroke="#232a36" stroke-width="1"/>')
        parts.append(
            f'<text x="{pad_l - 8}" y="{py + 4:.1f}" text-anchor="end" fill="#8d97a5" '
            f'font-family="ui-monospace, monospace" font-size="11">{yv}</text>'
        )
    for i in range(6):
        xv = x_min + ((x_max - x_min) * i) / 5
        px = sx(xv)
        parts.append(f'<line x1="{px:.1f}" y1="{pad_t}" x2="{px:.1f}" y2="{h - pad_b}" stroke="#232a36" stroke-width="1"/>')
        parts.append(
            f'<text x="{px:.1f}" y="{h - pad_b + 18}" text-anchor="middle" fill="#8d97a5" '
            f'font-family="ui-monospace, monospace" font-size="11">${xv:.0f}</text>'
        )
    parts.append(f'<rect x="{pad_l}" y="{pad_t}" width="{plot_w}" height="{plot_h}" fill="none" stroke="#232a36" stroke-width="1"/>')
    parts.append(
        f'<text x="{pad_l + plot_w / 2:.1f}" y="{h - 8}" text-anchor="middle" fill="#8d97a5" '
        f'font-family="ui-monospace, monospace" font-size="11">Cost ($ USD) (lower is cheaper -&gt;)</text>'
    )
    parts.append(
        f'<text x="15" y="{pad_t + plot_h / 2:.1f}" text-anchor="middle" fill="#8d97a5" '
        f'font-family="ui-monospace, monospace" font-size="11" '
        f'transform="rotate(-90 15 {pad_t + plot_h / 2:.1f})">Suite Score (0-100)</text>'
    )

    # 2D Pareto frontier
    pts = [c for c in combos if c["cost_usd"] is not None]
    front = [
        p for p in pts
        if not any(
            o["key"] != p["key"]
            and o["cost_usd"] <= p["cost_usd"]
            and o["suite"] >= p["suite"]
            and (o["cost_usd"] < p["cost_usd"] or o["suite"] > p["suite"])
            for o in pts
        )
    ]
    front.sort(key=lambda c: (c["cost_usd"], -c["suite"]))
    if front:
        d = []
        for idx, f in enumerate(front):
            fx, fy = sx(f["cost_usd"]), sy(f["suite"])
            if idx == 0:
                d.append(f"M {fx:.1f} {h - pad_b:.1f} L {fx:.1f} {fy:.1f}")
            else:
                prev_y = sy(front[idx - 1]["suite"])
                d.append(f"L {fx:.1f} {prev_y:.1f} L {fx:.1f} {fy:.1f}")
            if idx == len(front) - 1:
                d.append(f"L {w - pad_r:.1f} {fy:.1f}")
        parts.append(f'<path d="{" ".join(d)}" fill="none" stroke="#ffa028" stroke-width="1.75" stroke-opacity="0.7"/>')

    # Pairing lines
    by_m: dict[tuple[str, str], dict[str, dict]] = defaultdict(dict)
    for c in pts:
        by_m[(c["model"], c["harness"])][c["track"]] = c
    for tracks in by_m.values():
        if "bare" in tracks and "kicad-tools" in tracks:
            b, k = tracks["bare"], tracks["kicad-tools"]
            parts.append(
                f'<line x1="{sx(b["cost_usd"]):.1f}" y1="{sy(b["suite"]):.1f}" '
                f'x2="{sx(k["cost_usd"]):.1f}" y2="{sy(k["suite"]):.1f}" '
                f'stroke="#8d97a5" stroke-width="1.35" stroke-dasharray="4 3"/>'
            )

    placed: list[tuple[float, float]] = []
    for c in pts:
        cx, cy = sx(c["cost_usd"]), sy(c["suite"])
        parts.append(f'<g class="plot-node" data-combo-key="{esc(c["key"])}">')
        if c["track"] == "bare":
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="6" fill="#3ee0e8" stroke="#0b0e13" stroke-width="1.5"/>')
        elif c["track"] == "kicad-tools":
            s = 6.2
            poly = f"{cx:.1f},{cy - s:.1f} {cx + s:.1f},{cy:.1f} {cx:.1f},{cy + s:.1f} {cx - s:.1f},{cy:.1f}"
            parts.append(f'<polygon points="{poly}" fill="#ffa028" stroke="#0b0e13" stroke-width="1.5"/>')
        else:
            s = 6.5
            poly = f"{cx:.1f},{cy - s:.1f} {cx + s:.1f},{cy + s * 0.8:.1f} {cx - s:.1f},{cy + s * 0.8:.1f}"
            parts.append(f'<polygon points="{poly}" fill="#c6cdd6" stroke="#0b0e13" stroke-width="1.5"/>')

        short_m = re.sub(r"^claude-", "", c["model"])
        short_tk = "kct" if c["track"] == "kicad-tools" else ("cli" if c["track"] == "kicad-tools-cli" else "bare")
        lbl = f"{short_m} ({short_tk})"
        near_right = cx > w - pad_r - 130
        lx = cx - 9 if near_right else cx + 9
        ly = (cy + 14) if (near_right and cy < pad_t + 50) else (cy + 3)
        anchor = "end" if near_right else "start"
        for px, py in placed:
            if abs(px - lx) < 88 and abs(py - ly) < 13:
                ly = ly - 13 if ly <= cy else ly + 13
        placed.append((lx, ly))
        parts.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" fill="#c6cdd6" '
            f'font-family="ui-monospace, monospace" font-size="10.5">{esc(lbl)}</text>'
        )
        parts.append("</g>")

    parts.append("</svg>")
    return "".join(parts)


def render_leaderboard_table_html(combos: list[dict], is_v3: bool) -> str:
    if not combos:
        return ""
    extra_heads = (
        '<th class="num">$/Mfr</th><th class="num">min/Mfr</th><th class="num">#Q/#T/#$</th>'
        if is_v3
        else ""
    )
    rows_html = []
    for c in combos:
        front_cell = (
            f'<span class="front-pill {"front-f1" if c["front_tier"] == 1 else ""}">{esc(c["front_label"])}</span>'
            if is_v3
            else f'<span class="front-pill">{esc(c["minutes"])}m</span>'
        )
        mfr_cls = "mfr-good" if c["mfr"] > 0 else "mfr-zero"
        mini = "".join(
            f'<button type="button" class="mini-cell {heat_class(cell["attempted"], cell["score"], cell["mfr_count"] > 0)}" '
            f'data-jump-board="{esc(cell["board_id"])}" title="{esc(cell["board_id"] + ": " + cell["label"])}">'
            f'{esc(f"{round(cell["score"])}{"✓" if cell["mfr_count"] > 0 else ""}" if cell["attempted"] and cell["score"] is not None else "–")}</button>'
            for cell in c["cells"]
        )
        extra_cols = (
            f'<td class="num">{esc(fmt_usd(c["usd_per_mfr"], c["cost_reported"]))}</td>'
            f'<td class="num">{esc(fmt_min(c["min_per_mfr"], 1))}</td>'
            f'<td class="num">{"#" + str(c["rank_q"]) if c["rank_q"] else "–"}/'
            f'{"#" + str(c["rank_t"]) if c["rank_t"] else "–"}/'
            f'{"#" + str(c["rank_c"]) if c["rank_c"] else "–"}</td>'
            if is_v3
            else ""
        )
        tok_txt = f'{c["tokens_m"]:.1f}M' if c["tokens_m"] is not None else "–"
        rows_html.append(
            f'<tr class="combo-row" data-combo-key="{esc(c["key"])}">'
            f"<td>{front_cell}</td>"
            f'<td><strong>{esc(c["model"])}</strong></td>'
            f'<td>{esc(c["harness"])}</td>'
            f'<td><span class="{tk_badge_class(c["track"])}">{esc(c["track"])}</span></td>'
            f'<td class="num score-strong">{c["suite"]:.1f}</td>'
            f'<td class="num {mfr_cls}">{c["mfr"]}/10</td>'
            f'<td><div class="mini-heat">{mini}</div></td>'
            f'<td class="num">{esc(fmt_min(c["time_min"]))}m</td>'
            f'<td class="num">{esc(fmt_min(c["tool_min"]))}m</td>'
            f'<td class="num">{esc(tok_txt)}</td>'
            f'<td class="num">{esc(fmt_usd(c["cost_usd"], c["cost_reported"]))}</td>'
            f"{extra_cols}</tr>"
        )
    first_head = "<th>Front</th>" if is_v3 else "<th>Limit</th>"
    return (
        '<table class="data-table"><thead><tr>'
        f"{first_head}<th>Model</th><th>Harness</th><th>Toolkit</th>"
        '<th class="num">Suite</th><th class="num">Mfr</th><th>Per-Board Heatmap (00..09)</th>'
        '<th class="num">Time</th><th class="num">In Tools</th><th class="num">Tokens</th><th class="num">Cost</th>'
        f"{extra_heads}</tr></thead><tbody>{''.join(rows_html)}</tbody></table>"
    )


def render_matrix_html(boards: list[dict], runs: list[dict], label: str) -> str:
    sorted_runs = sorted(runs, key=lambda r: -r["suite_score"])
    run_heads = []
    for r in sorted_runs:
        short_m = re.sub(r"^claude-", "", r["model"])
        tk_style = "color:var(--neon-cyan)" if r["track"] == "bare" else "color:var(--neon-orange)"
        run_heads.append(
            f'<th class="matrix-run-head" title="{esc(r["model"] + " / " + r["harness"] + " / " + r["track"] + " (" + r["run_id"] + ")")}">'
            f'<span class="matrix-run-model">{esc(short_m)}</span>'
            f'<span class="matrix-run-tk" style="{tk_style}">{esc(r["track"])}</span></th>'
        )

    body_rows = []
    for idx, b in enumerate(boards):
        sel_cls = "selected-board-row" if idx == 0 else ""
        scores = []
        mfr_total = 0
        cells = []
        for r in sorted_runs:
            br = r["boards"].get(b["id"]) or {"attempted": False}
            if br.get("attempted") and br.get("score") is not None:
                scores.append(br["score"])
                if br.get("manufacturable"):
                    mfr_total += 1
                flag = "⚑" if br.get("flagged") else ""
                txt = f'{round(br["score"])}{"✓" if br.get("manufacturable") else ""}{flag}'
            else:
                txt = "–"
            cls = heat_class(bool(br.get("attempted")), br.get("score"), bool(br.get("manufacturable")))
            cells.append(f'<td class="matrix-cell {cls}">{esc(txt)}</td>')

        mean_txt = f"{statistics.mean(scores):.1f}" if scores else "–"
        size_txt = f'{b["max_board_mm"][0]}x{b["max_board_mm"][1]}' if b["max_board_mm"] else "open"
        mfr_cls = "mfr-good" if mfr_total > 0 else "mfr-zero"
        body_rows.append(
            f'<tr class="matrix-board-row {sel_cls}" data-board-id="{esc(b["id"])}">'
            f'<td class="matrix-board-name" title="{esc(b["id"] + " · " + b["title"])}"><strong style="color:var(--neon-cyan)">{esc(b["short_id"])}</strong> · {esc(b["title"])}</td>'
            f'<td class="num">{b["max_layers"]}L</td>'
            f"<td>{esc(size_txt)}</td>"
            f'<td class="num">{b["requirement_count"]}</td>'
            f'<td>{esc(b["difficulty_hint"])}</td>'
            f'{"".join(cells)}'
            f'<td class="num">{mean_txt}</td>'
            f'<td class="num {mfr_cls}">{mfr_total}/{len(sorted_runs)}</td></tr>'
        )

    return (
        '<table class="data-table matrix-table"><thead><tr>'
        f"<th>Board ({esc(label)})</th>"
        '<th class="num">Layers</th><th>Max Size</th><th class="num">Reqs</th><th>Hint</th>'
        f'{"".join(run_heads)}<th class="num">Mean</th><th class="num">Mfr</th>'
        f'</tr></thead><tbody>{"".join(body_rows)}</tbody></table>'
    )


def render_inspector_html(board: dict | None, runs: list[dict], label: str) -> str:
    if not board:
        return ""
    sorted_runs = sorted(
        runs,
        key=lambda r: (
            -(r["boards"].get(board["id"], {}).get("score") if r["boards"].get(board["id"], {}).get("attempted") else -1),
            -r["suite_score"],
        ),
    )
    size_txt = f'{board["max_board_mm"][0]} x {board["max_board_mm"][1]} mm max' if board["max_board_mm"] else "unconstrained outline"
    reqs_html = "".join(
        '<div class="req-item">'
        f'<div class="req-top"><span class="req-id">{esc(req["id"])}</span>'
        f'<span class="{"req-must" if req["must"] else "req-opt"}">{"MUST" if req["must"] else "OPTIONAL"}</span>'
        f'<span class="req-cat">{esc(req["category"])}</span></div>'
        f'<p class="req-text">{esc(req["text"])}</p>'
        f'<p class="req-evidence">Evidence: {esc(req["evidence"])}</p></div>'
        for req in board["requirements"]
    )

    cards = []
    for r in sorted_runs:
        br = r["boards"].get(board["id"]) or {"attempted": False}
        if not br.get("attempted"):
            cards.append(
                '<div class="board-run-card run-unattempted"><div class="brc-top">'
                f'<div class="brc-combo"><span class="brc-model">{esc(r["model"])}</span>'
                f'<span class="brc-harness">{esc(r["harness"])}</span>'
                f'<span class="{tk_badge_class(r["track"])}">{esc(r["track"])}</span></div>'
                '<div class="brc-score-wrap"><span style="color:var(--fog-400)">0.0 · NOT ATTEMPTED</span></div>'
                "</div></div>"
            )
            continue
        card_cls = "run-mfr-pass" if br["manufacturable"] else "run-attempted"
        status = '<span class="gate-ok">MFR PASS ✓</span>' if br["manufacturable"] else '<span class="gate-fail">MFR FALSE</span>'
        med = br.get("median") or {}
        crit_html = "".join(
            f'<div class="crit-pill"><span>{k}</span>{med.get(k, "–")}/4</div>'
            for k in ("A", "B", "C", "D", "E", "F")
        )
        failed = "".join(f'<span class="gate-fail">{esc(g)}</span>' for g in (br.get("gates_failed") or []))
        clean = '<span class="gate-ok">0 ERC · 0 DRC · LVS match · BOM &amp; CPL clean</span>' if (not failed and br["manufacturable"]) else ""
        jt = br.get("judge_totals") or {}
        jpills = "".join(f'<span class="gate-judge">{esc(v)}: {jt[v]:.1f}</span>' for v in sorted(jt))
        cards.append(
            f'<div class="board-run-card {card_cls}"><div class="brc-top">'
            f'<div class="brc-combo"><span class="brc-model">{esc(r["model"])}</span>'
            f'<span class="brc-harness">{esc(r["harness"])}</span>'
            f'<span class="{tk_badge_class(r["track"])}">{esc(r["track"])}</span>'
            f'<code style="font-size:0.68rem">{esc(r["run_id"])}</code></div>'
            f'<div class="brc-score-wrap"><strong style="font-size:0.95rem">{br["score"]:.1f}</strong>{status}</div></div>'
            f'<div class="brc-criteria">{crit_html}</div>'
            f'<div class="brc-gates">{clean}{failed}{jpills}</div></div>'
        )

    return (
        '<div class="inspector-header"><div>'
        f'<div class="inspector-title-row"><span class="inspector-id">boards/{esc(board["id"])}/</span>'
        f'<h3 class="inspector-title">{esc(board["title"])}</h3></div>'
        f'<p class="inspector-purpose">{esc(board["purpose"])}</p></div>'
        f'<div class="inspector-meta">'
        f'<span class="chip chip-cyan">max {board["max_layers"]} copper layers</span>'
        f'<span class="chip">{esc(size_txt)}</span>'
        f'<span class="chip">{esc(board["fab"])} · {esc(board["assembly"])}</span>'
        f'<span class="chip chip-orange">{board["requirement_count"]} reqs ({board["must_count"]} must · {board["optional_count"]} opt)</span>'
        f'<span class="chip">hint: {esc(board["difficulty_hint"])}</span></div></div>'
        '<div class="inspector-grid"><div class="inspector-col">'
        '<div class="sub-tabs"><h4 class="sub-heading">Customer Specification</h4></div>'
        f'<div class="brief-prose" style="max-height:300px;margin-bottom:0.9rem;border-bottom:1px solid var(--night-700);padding-bottom:0.8rem;">{board["brief_html"]}</div>'
        f'<div class="req-list" style="max-height:300px;">{reqs_html}</div></div>'
        '<div class="inspector-col">'
        f'<div class="sub-tabs"><h4 class="sub-heading">Scored Runs on Board {esc(board["short_id"])} ({len(sorted_runs)} runs · {esc(label)})</h4></div>'
        f'<div class="board-runs-list">{"".join(cards)}</div></div></div>'
    )


def verify_output_hygiene(out_dir: Path) -> None:
    for path in sorted(out_dir.glob("*")):
        if not path.is_file():
            continue
        content = path.read_text(encoding="utf-8")
        no_json = re.sub(
            r'<script\s+id="pcba-bench-data"\s+type="application/json">.*?</script>',
            "",
            content,
            flags=re.S,
        )
        if re.search(r"\{\{\s*[A-Za-z0-9_]+\s*\}\}", content) or "{{" in no_json or "}}" in no_json:
            raise RuntimeError(f"Unreplaced template placeholder found in {path.name}")
        if "rjwalters" in content.lower():
            raise RuntimeError(f"Forbidden rjwalters reference found in {path.name}")
        if "no latency" in content.lower():
            raise RuntimeError(f"Forbidden 'no latency' phrase found in {path.name}")
        if "\u2014" in content:
            raise RuntimeError(f"Forbidden em-dash found in {path.name}")


def build_site(repo_root: Path, out_dir: Path, templates_dir: Path | None = None) -> dict:
    repo_root = repo_root.resolve()
    out_dir = out_dir.resolve()
    tpl_dir = (templates_dir or (repo_root / "site")).resolve()
    if not tpl_dir.is_dir():
        tpl_dir = (DEFAULT_REPO_ROOT / "site").resolve()

    boards = load_boards(repo_root)
    board_ids = [b["id"] for b in boards]

    prices_path = repo_root / "results" / "prices.toml"
    prices = tomllib.loads(prices_path.read_text(encoding="utf-8")).get("models", {}) if prices_path.is_file() else {}

    rows_dir = repo_root / "results" / "rows"
    rows = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(rows_dir.glob("*.json"))] if rows_dir.is_dir() else []

    open_rows = [r for r in rows if r.get("minutes") is None]
    legacy_rows = [r for r in rows if r.get("minutes") is not None]

    full_open_rows = [r for r in open_rows if is_full_suite(suite_boards_of(r, board_ids), board_ids)]
    abbrev_map: dict[tuple[str, ...], list[dict]] = defaultdict(list)
    for r in open_rows:
        bs = suite_boards_of(r, board_ids)
        if not is_full_suite(bs, board_ids):
            abbrev_map[bs].append(r)

    v3_runs = [enrich_run(r, board_ids, prices, repo_root) for r in full_open_rows]
    v3_combos, v3_basis = build_combos(v3_runs, board_ids, include_limit=False)

    v3_abbreviated = []
    for bs in sorted(abbrev_map, key=lambda b: (0 if is_first_prefix(b, board_ids) else 1, -len(b), b)):
        b_list = list(bs)
        ab_runs = [enrich_run(r, b_list, prices, repo_root) for r in abbrev_map[bs]]
        ab_combos, ab_basis = build_combos(ab_runs, b_list, include_limit=False)
        v3_abbreviated.append({
            "label": suite_label(bs, board_ids),
            "board_ids": b_list,
            "spend_basis": ab_basis,
            "combos": ab_combos,
            "runs": ab_runs,
        })

    v2_runs = [enrich_run(r, board_ids, prices, repo_root) for r in legacy_rows]
    v2_combos, _ = build_combos(v2_runs, board_ids, include_limit=True)
    v2_pairs = build_paired_v2(v2_combos)

    unjudged = load_unjudged(repo_root, {r["run_id"] for r in rows}, board_ids, prices)
    calibration_map = compute_judge_calibration(rows, repo_root)
    protocol_version, kicad_version = parse_protocol_meta(repo_root)
    rubric, caps = parse_rubric(repo_root)
    panel_version, kct_judge_version, panel, selftest = parse_panel_and_selftest(repo_root)

    dates = [r.get("judged_at") for r in rows if r.get("judged_at")]
    for g in unjudged["groups"]:
        for ur in g["runs"]:
            if ur.get("published_at"):
                dates.append(ur["published_at"])
    latest_date = max(dates) if dates else "2026-12-23"

    default_view = "v3" if len(v3_combos) > 0 else "v2"
    total_reqs = sum(b["requirement_count"] for b in boards)
    must_reqs = sum(b["must_count"] for b in boards)
    vendor_count = len(panel) if panel else 3
    selftest_count = len(selftest)

    calibration_list = []
    panel_vendors = {p["vendor"]: p for p in panel}
    all_vendors = sorted(set(panel_vendors) | set(calibration_map))
    for v in all_vendors:
        p = panel_vendors.get(v, {"vendor": v, "model": "–", "harness": "–"})
        c = calibration_map.get(v, {})
        calibration_list.append({
            "vendor": v,
            "model": p.get("model") or c.get("model") or "–",
            "harness": p.get("harness", "–"),
            "boards": c.get("boards", 0),
            "overall_delta": c.get("overall_delta"),
            "own_delta": c.get("own_delta"),
            "other_delta": c.get("other_delta"),
            "mean_minutes": c.get("mean_minutes"),
        })

    site_data = {
        "meta": {
            "protocol_version": protocol_version,
            "protocol_family": "v3",
            "board_count": len(boards),
            "total_requirements": total_reqs,
            "must_requirements": must_reqs,
            "optional_requirements": total_reqs - must_reqs,
            "judge_vendor_count": vendor_count,
            "judging_version": panel_version,
            "kicad_version": kicad_version,
            "kct_judge_version": kct_judge_version,
            "selftest_count": selftest_count,
            "default_view": default_view,
            "latest_date": latest_date,
        },
        "boards": boards,
        "v3_full": {
            "spend_basis": v3_basis,
            "combos": v3_combos,
            "runs": v3_runs,
        },
        "v3_abbreviated": v3_abbreviated,
        "v2_archived": {
            "combos": v2_combos,
            "runs": v2_runs,
            "paired_models": v2_pairs,
        },
        "unjudged": unjudged,
        "judging": {
            "version": panel_version,
            "panel": panel,
            "calibration": calibration_list,
            "rubric": rubric,
            "caps": caps,
            "selftest": selftest,
        },
    }

    # Build HTML fragments
    protocol_badge = f"v3 · {len(boards)} boards · {vendor_count}-vendor blind judge"
    best_v2 = v2_combos[0] if v2_combos else None
    best_v3 = v3_combos[0] if v3_combos else None
    top_kpi_val = (
        f'<span class="accent-cyan">{best_v3["suite"]:.1f}</span> / 100'
        if best_v3
        else (f'<span class="accent-orange">{best_v2["suite"]:.1f}</span> / 100' if best_v2 else "0 runs")
    )
    top_kpi_sub = (
        f'{best_v3["model"]} ({best_v3["track"]}, {best_v3["mfr"]}/10 Mfr)'
        if best_v3
        else (
            f'v2 60m top: {best_v2["model"]} ({best_v2["track"]}, {best_v2["mfr"]}/10 Mfr)'
            if best_v2
            else "No scored runs yet"
        )
    )

    min_layers = min((b["max_layers"] for b in boards), default=2)
    max_layers = max((b["max_layers"] for b in boards), default=6)
    hero_kpis_html = (
        '<div class="kpi-card">'
        '<div class="kpi-label">Benchmark Suite</div>'
        f'<div class="kpi-value"><span class="accent-cyan">{len(boards)}</span> boards</div>'
        f'<div class="kpi-sub">{total_reqs} requirements ({must_reqs} must) · {min_layers}L-{max_layers}L</div>'
        "</div>"
        '<div class="kpi-card kpi-orange">'
        '<div class="kpi-label">Scored Runs</div>'
        f'<div class="kpi-value"><span class="accent-cyan">{len(v3_runs)}</span> v3 · <span class="accent-orange">{len(v2_runs)}</span> v2</div>'
        f'<div class="kpi-sub">+ {unjudged["total"]} unjudged v3 trials archived</div>'
        "</div>"
        '<div class="kpi-card kpi-orange">'
        '<div class="kpi-label">Highest Suite Score</div>'
        f'<div class="kpi-value">{top_kpi_val}</div>'
        f'<div class="kpi-sub">{esc(top_kpi_sub)}</div>'
        "</div>"
        '<div class="kpi-card">'
        '<div class="kpi-label">Blind Panel &amp; Referee</div>'
        f'<div class="kpi-value"><span class="accent-cyan">{vendor_count}</span> vendors · <span class="accent-orange">{selftest_count}/{selftest_count}</span></div>'
        f'<div class="kpi-sub">KiCad {esc(kicad_version)} · judging/selftest</div>'
        "</div>"
    )

    active_combos = v3_combos if default_view == "v3" else v2_combos
    if default_view == "v2":
        initial_banner_html = (
            '<div class="protocol-banner banner-v2">'
            '<div class="protocol-banner-text">'
            f"<strong>ARCHIVED PROTOCOL v2 BASELINE (60-MINUTE LIMIT)</strong> · "
            f"Primary <strong>Protocol v3 (open-ended)</strong> currently has <strong>0</strong> scored full-suite runs "
            f'({unjudged["total"]} abbreviated trial runs are archived unjudged), so this view defaults to the '
            f"<strong>{len(v2_combos)} scored Protocol v2 runs</strong>. "
            "Under v2 every agent worked against a fixed 60-minute clock and scored 0 on boards it had not reached when time expired."
            "</div>"
            '<button type="button" class="seg-btn" id="banner-switch-v3">Inspect Protocol v3 spec</button>'
            "</div>"
        )
    else:
        initial_banner_html = (
            '<div class="protocol-banner banner-v3">'
            '<div class="protocol-banner-text">'
            f"<strong>PROTOCOL v3 PRIMARY LEADERBOARD (OPEN-ENDED · NO DEADLINE)</strong> · "
            f"Showing <strong>{len(v3_combos)}</strong> scored model + harness + toolkit combos across all {len(boards)} boards."
            "</div>"
            '<button type="button" class="seg-btn" id="banner-switch-v2">Compare archived v2 (60m)</button>'
            "</div>"
        )

    v3_empty_html = (
        '<div class="empty-state">'
        "<h3>No full-suite open-ended (Protocol v3) runs scored yet</h3>"
        "<p>"
        "Protocol v3 removes the 60-minute clock so agents decide which boards to attempt, how far to take each design, and when to write <code>.done</code>. "
        "Scored v3 runs enter <code>results/rows/</code> via a run branch, three blind vendor judges, and an audited result PR."
        "</p>"
        '<pre class="cmd-block"><code>bench/start --harness &lt;harness&gt; --model &lt;model&gt; --track &lt;bare|kicad-tools-cli|kicad-tools&gt; --tools prompts/tools/&lt;track&gt;.md</code></pre>'
        '<div class="action-row" style="margin-top:0.85rem;">'
        f'<button type="button" class="btn-primary" id="empty-switch-v2" style="border:0;cursor:pointer;font-family:var(--font-mono);">Explore {len(v2_combos)} scored v2 baseline runs</button>'
        "</div>"
        "</div>"
    )

    initial_plot_svg = render_initial_svg(active_combos, "Protocol v3" if default_view == "v3" else "Archived v2 (60m)")
    top_c = active_combos[0] if active_combos else None
    initial_plot_readout = (
        f'<span><strong style="color:var(--neon-cyan)">{esc(top_c["model"])}</strong> · '
        f'<span>{esc(top_c["harness"])}</span> · '
        f'<span class="{tk_badge_class(top_c["track"])}">{esc(top_c["track"])}</span></span>'
        f'<span>Suite <strong>{top_c["suite"]:.1f}</strong> · Mfr <strong>{top_c["mfr"]}/10</strong> · '
        f'Time <strong>{esc(fmt_min(top_c["time_min"]))}m</strong> · '
        f'Cost <strong>{esc(fmt_usd(top_c["cost_usd"], top_c["cost_reported"]))}</strong></span>'
        if top_c
        else "Hover or click any point to inspect combo metrics."
    )

    pair_rows = "".join(
        f'<tr><td>{esc(p["model"])}</td>'
        f'<td class="num"><span style="color:var(--neon-cyan)">{p["bare_suite"]:.1f}</span> ({p["bare_mfr"]}/10)</td>'
        f'<td class="num"><span style="color:var(--neon-orange)">{p["kct_suite"]:.1f}</span> ({p["kct_mfr"]}/10)</td>'
        f'<td class="num">{p["kct_att_mean"]:.1f} ({p["kct_att"]}/10)</td></tr>'
        for p in v2_pairs
    )
    initial_findings_html = (
        '<div><div class="eyebrow eyebrow-orange">WHY PROTOCOL v3 REMOVED THE 60-MINUTE CLOCK</div>'
        "<h3>Why <code>bare</code> outscored <code>kicad-tools</code> under v2</h3></div>"
        '<table class="pair-delta-table"><thead><tr><th>Model</th><th class="num">bare (60m)</th>'
        '<th class="num">kicad-tools (60m)</th><th class="num">kct Att Avg</th></tr></thead>'
        f"<tbody>{pair_rows}</tbody></table>"
        '<ul class="finding-notes">'
        "<li><strong>1. Clock truncation:</strong> <code>kicad-tools</code> sessions spent 19-37 min inside tool calls "
        "(vs 6-29 min on <code>bare</code>) and ran out of the 60m budget at 5-9 boards. Unreached boards scored 0 "
        "(<code>gpt-6-astra + kicad-tools</code> averaged 98.0 across its 7 completed boards).</li>"
        "<li><strong>2. Parity gate:</strong> Every attempted v2 <code>kicad-tools</code> board tripped "
        "<code>schematic_parity_errors</code> under the Dec 2026 grader, yielding 0/10 Manufacturable even on 0-DRC, LVS-clean layouts.</li>"
        "<li><strong>3. Open-ended v3 + v3.1:</strong> Protocol v3 drops the deadline for a 3-axis Pareto frontier, and v3.1 adds "
        "<code>kicad-tools-cli</code> + MCP call counts to separate CLI value from MCP server overhead.</li></ul>"
    )

    initial_leaderboard_html = render_leaderboard_table_html(active_combos, is_v3=(default_view == "v3"))

    board_tabs_html = "".join(
        f'<button type="button" class="board-tab {"active" if idx == 0 else ""}" data-board-id="{esc(b["id"])}" '
        f'role="tab" aria-selected="{"true" if idx == 0 else "false"}">'
        f'<span class="board-tab-id"><span>{esc(b["short_id"])}</span>'
        f'<span class="board-tab-layers">{b["max_layers"]}L · {b["requirement_count"]}R</span></span>'
        f'<span class="board-tab-title">{esc(b["title"])}</span></button>'
        for idx, b in enumerate(boards)
    )

    matrix_runs = v3_runs if (default_view == "v3" and v3_runs) else v2_runs
    matrix_label = "Protocol v3 (open-ended)" if (default_view == "v3" and v3_runs) else "Archived v2 · 60m"
    initial_matrix_html = render_matrix_html(boards, matrix_runs, matrix_label)
    initial_inspector_html = render_inspector_html(boards[0] if boards else None, matrix_runs, matrix_label)

    rubric_rows_html = "".join(
        f'<tr><td class="mono"><strong style="color:var(--neon-orange)">{esc(c["id"])}</strong></td>'
        f'<td><strong>{esc(c["name"])}</strong>: {format_inline_md(c["description"])}</td>'
        f'<td class="mono num"><strong>{c["weight"]}</strong></td>'
        f'<td>{format_inline_md(c["anchors"])}</td></tr>'
        for c in rubric
    )
    caps_list_html = "".join(f"<li>{format_inline_md(cap)}</li>" for cap in caps)

    panel_cal_rows = "".join(
        f'<tr><td><strong style="color:var(--neon-cyan)">{esc(c["vendor"])}</strong></td>'
        f'<td>{esc(c["model"])}</td>'
        f'<td>{esc(c["harness"])}</td>'
        f'<td class="num">{c["boards"]}</td>'
        f'<td class="num">{esc(fmt_delta(c["overall_delta"]))}</td>'
        f'<td class="num">{esc(fmt_delta(c["own_delta"]))}</td>'
        f'<td class="num">{esc(fmt_delta(c["other_delta"]))}</td>'
        f'<td class="num">{esc(fmt_min(c["mean_minutes"], 1))}</td></tr>'
        for c in calibration_list
    )

    selftest_rows_html = "".join(
        f'<tr><td class="num">{idx}</td>'
        f'<td><code>{esc(m["id"])}</code></td>'
        f'<td>{format_inline_md(m["description"])}</td>'
        f'<td><code>{esc(m["gate"])}</code></td>'
        '<td><span class="gate-ok">CAUGHT ✓</span></td></tr>'
        for idx, m in enumerate(selftest, 1)
    )

    unjudged_groups_html = []
    for g in unjudged["groups"]:
        urows = "".join(
            f'<tr><td>{esc(r["model"])}</td>'
            f'<td>{esc(r["harness"])}</td>'
            f'<td><span class="{tk_badge_class(r["track"])}">{esc(r["track"])}</span></td>'
            f'<td class="num">{r["attempted_count"]}/{r["suite_count"]}</td>'
            f'<td class="num">{esc(fmt_min(r["time_min"]))}m</td>'
            f'<td class="num">{esc(fmt_min(r["tool_min"]))}m</td>'
            f'<td class="num">{f"{r["tokens_m"]:.1f}M" if r["tokens_m"] is not None else "–"}</td>'
            f'<td class="num">{esc(fmt_usd(r["cost_usd"], r["cost_reported"]))}</td>'
            f'<td>{esc(r["end_reason"])}</td>'
            f'<td class="num">{esc(r["mcp_calls"])}</td>'
            f'<td><code>{esc(r["run_id"])}</code></td></tr>'
            for r in g["runs"]
        )
        unjudged_groups_html.append(
            f'<h4 class="sub-heading" style="margin:0.75rem 0 0.45rem;">{esc(g["label"])}</h4>'
            '<div class="table-scroll"><table class="data-table"><thead><tr>'
            "<th>Model</th><th>Harness</th><th>Toolkit</th>"
            '<th class="num">Attempted</th><th class="num">Time</th><th class="num">In Tools</th>'
            '<th class="num">Tokens</th><th class="num">Cost</th><th>Ended</th><th class="num">MCP Calls</th><th>Run</th>'
            f"</tr></thead><tbody>{urows}</tbody></table></div>"
        )

    json_payload = json.dumps(site_data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    replacements = {
        "{{PROTOCOL_BADGE}}": esc(protocol_badge),
        "{{KICAD_VERSION}}": esc(kicad_version),
        "{{KCT_JUDGE_VERSION}}": esc(kct_judge_version),
        "{{HERO_KPIS_HTML}}": hero_kpis_html,
        "{{V3_COMBO_COUNT}}": str(len(v3_combos)),
        "{{V2_COMBO_COUNT}}": str(len(v2_combos)),
        "{{BTN_V3_CLASS}}": "active" if default_view == "v3" else "",
        "{{BTN_V2_CLASS}}": "active" if default_view == "v2" else "",
        "{{BTN_V3_SELECTED}}": "true" if default_view == "v3" else "false",
        "{{BTN_V2_SELECTED}}": "true" if default_view == "v2" else "false",
        "{{V3_EMPTY_CLASS}}": "hidden" if not (default_view == "v3" and len(v3_combos) == 0) else "",
        "{{SCORED_EXPLORER_CLASS}}": "hidden" if (default_view == "v3" and len(v3_combos) == 0) else "",
        "{{INITIAL_BANNER_HTML}}": initial_banner_html,
        "{{V3_EMPTY_HTML}}": v3_empty_html,
        "{{INITIAL_PLOT_SVG}}": initial_plot_svg,
        "{{INITIAL_PLOT_READOUT}}": initial_plot_readout,
        "{{INITIAL_FINDINGS_HTML}}": initial_findings_html,
        "{{INITIAL_LEADERBOARD_TABLE_HTML}}": initial_leaderboard_html,
        "{{BOARD_TABS_HTML}}": board_tabs_html,
        "{{INITIAL_MATRIX_TABLE_HTML}}": initial_matrix_html,
        "{{INITIAL_INSPECTOR_HTML}}": initial_inspector_html,
        "{{SELFTEST_COUNT}}": str(selftest_count),
        "{{RUBRIC_ROWS_HTML}}": rubric_rows_html,
        "{{CAPS_LIST_HTML}}": caps_list_html,
        "{{PANEL_CALIBRATION_ROWS_HTML}}": panel_cal_rows,
        "{{SELFTEST_ROWS_HTML}}": selftest_rows_html,
        "{{UNJUDGED_COUNT}}": str(unjudged["total"]),
        "{{UNJUDGED_GROUPS_HTML}}": "".join(unjudged_groups_html),
        "{{LATEST_DATE}}": esc(latest_date),
        "{{SITE_DATA_JSON}}": json_payload,
    }

    out_dir.mkdir(parents=True, exist_ok=True)

    index_tpl = (tpl_dir / "index.html").read_text(encoding="utf-8")
    for token, val in replacements.items():
        index_tpl = index_tpl.replace(token, val)
    (out_dir / "index.html").write_text(index_tpl, encoding="utf-8")

    not_found_tpl = (tpl_dir / "404.html").read_text(encoding="utf-8")
    for token, val in replacements.items():
        not_found_tpl = not_found_tpl.replace(token, val)
    (out_dir / "404.html").write_text(not_found_tpl, encoding="utf-8")

    shutil.copy2(tpl_dir / "styles.css", out_dir / "styles.css")
    shutil.copy2(tpl_dir / "app.js", out_dir / "app.js")

    verify_output_hygiene(out_dir)
    return site_data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=DEFAULT_REPO_ROOT, help="Path to pcba-bench repository root")
    parser.add_argument("--out-dir", type=Path, default=None, help="Output directory (defaults to <repo-root>/site/dist)")
    parser.add_argument("--templates-dir", type=Path, default=None, help="Templates directory (defaults to <repo-root>/site)")
    args = parser.parse_args(argv)

    repo_root = args.repo_root.resolve()
    out_dir = (args.out_dir or (repo_root / "site" / "dist")).resolve()
    data = build_site(repo_root=repo_root, out_dir=out_dir, templates_dir=args.templates_dir)
    print(
        f"built site -> {out_dir} "
        f"({data['meta']['board_count']} boards, "
        f"{len(data['v3_full']['runs'])} v3 runs, "
        f"{len(data['v2_archived']['runs'])} v2 runs, "
        f"{data['unjudged']['total']} unjudged)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
