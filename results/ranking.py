"""Leaderboard ranking rules shared by `results/render` (Markdown) and `scripts/build-site.py`.

Both render model/harness/toolkit combos over the same three axes, `(Suite ↑, Time ↓, Spend ↓)`,
so the Pareto tiers, the per-axis competition ranks and the v3 combo ordering live here once.
Each renderer passes the combo values it already computes: the site rounds suite score, time
and USD cost before ranking, Markdown ranks its unrounded aggregates. Standard library only.
"""

from __future__ import annotations

import math
from typing import NamedTuple


def pareto_tiers(items: list[dict]) -> tuple[dict[str, int], str]:
    """Assign 1-based Pareto front tiers (`1` = frontier) over `(Suite ↑, Time ↓, Spend ↓)`.

    Returns `(id -> tier, spend_basis)` where `spend_basis` is `"usd"` when every time-measured
    item has a USD cost, else `"tokens"`.
    """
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
    """1-based standard competition ranking (ties share rank); items missing `field` are omitted."""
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


class ComboRanking(NamedTuple):
    """Where one board set's open-ended combos place.

    `ordered` is the display order (front tier, complete before incomplete, suite ↓, time ↑,
    spend ↑, then model, harness, toolkit). The three rank maps and `tiers` are keyed by the
    combo's `key`; a combo absent from a map has no place on that axis.
    """

    ordered: list[dict]
    tiers: dict[str, int]
    quality_ranks: dict[str, int]
    time_ranks: dict[str, int]
    spend_ranks: dict[str, int]
    spend_basis: str


def rank_combos(combos: list[dict]) -> ComboRanking:
    """Rank open-ended combos: Pareto front tiers, Quality / Time / Spend ranks and row order.

    Only combos that attempted the full target board set compete on the Pareto frontier and on
    the Time and Spend axes, which prevents early-bailing partial runs from claiming F1 via a
    low time or cost; Quality ranks every combo. Whenever a complete combo has a Manufacturable
    board, complete combos with none leave those three rankings too. Spend is USD cost when
    every eligible combo is timed and priced, else total tokens.
    """
    eligible = [c for c in combos if c["complete_suite"]]
    if any(c["mfr"] > 0 for c in eligible):
        eligible = [c for c in eligible if c["mfr"] > 0]
    tiers, spend_basis = pareto_tiers(eligible)
    spend_field = "cost_usd" if spend_basis == "usd" else "tokens"
    ordered = sorted(
        combos,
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
    return ComboRanking(
        ordered=ordered,
        tiers=tiers,
        quality_ranks=competition_ranks(combos, "suite", descending=True, ndigits=1),
        time_ranks=competition_ranks(eligible, "time_min", descending=False, ndigits=1),
        spend_ranks=competition_ranks(eligible, spend_field, descending=False, ndigits=4),
        spend_basis=spend_basis,
    )
