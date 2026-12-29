"""Build the agent's workspace and fingerprint its inputs (PROTOCOL.md §2–§3)."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
INPUT_FILES = ("BRIEF.md", "requirements.toml", "board.toml")
MARKER = "---- TOOLS SUPPLEMENT"
# Reference toolkits (PROTOCOL.md §3): what each track's supplement declares.
TRACKS = {
    "bare": {"kct": False, "mcp": False},
    "kicad-tools-cli": {"kct": True, "mcp": False},
    "kicad-tools": {"kct": True, "mcp": True},
}
# Tracks no new run may use, mapped to their replacement (PROTOCOL.md §10). Their TRACKS
# entry stays, so that what their archived runs declared can still be read.
RETIRED_TRACKS = {"kicad-tools": "kicad-tools-cli"}


def track_tools(track: str | None) -> dict:
    """Declared tools of a reference track; empty for a custom toolkit."""
    return TRACKS.get((track or "").strip(), {})


def retired_message(track: str | None) -> str | None:
    """Why no new run or setup may use this track, or None if it is current."""
    name = (track or "").strip()
    if name not in RETIRED_TRACKS:
        return None
    return (f"the {name} track is retired (PROTOCOL.md §10): use {RETIRED_TRACKS[name]}. To repeat an "
            "archived run, use a checkout from before protocol v3.2")


def parse_agent(agent: str | None) -> tuple[str | None, str | None]:
    """Split a legacy `"harness / model"` label into `(harness, model)`."""
    if not agent or not agent.strip():
        return None, None
    if "/" in agent:
        harness, model = agent.split("/", 1)
        return harness.strip() or None, model.strip() or None
    return agent.strip(), None


def resolve_combo(agent: str | None = None, harness: str | None = None,
                  model: str | None = None) -> tuple[str, str, str]:
    """Return `(harness, model, agent)` from structured flags and/or legacy `--agent`."""
    parsed_h, parsed_m = parse_agent(agent)
    h = (harness or parsed_h or "").strip()
    m = (model or parsed_m or "").strip()
    if not h or not m:
        raise ValueError("specify both --harness and --model, or --agent 'harness / model'")
    label = agent.strip() if agent and agent.strip() and not (harness or model) else f"{h} / {m}"
    return h, m, label


def checked_runs_dir(path: Path) -> Path:
    root = path.expanduser().resolve()
    if root.is_relative_to(REPO):
        raise SystemExit("--runs-dir must be outside the pcba-bench checkout (PROTOCOL.md §2)")
    return root


def prompt_text(data: bytes) -> str:
    # Match text-mode reads even when a custom supplement uses CRLF.
    text = data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    return re.sub(r"<!--.*?-->\s*", "", text, count=1, flags=re.S)


def write_workspace(ws: Path, run: dict, supplement: bytes, read: Callable[[str], bytes]) -> dict:
    """Copy the declared inputs from a checkout or Git revision into a new directory."""
    ws.mkdir(parents=True)
    inputs = {}
    for board in run["boards"]:
        board_dir = ws / "boards" / board
        board_dir.mkdir(parents=True)
        inputs[board] = {}
        for name in INPUT_FILES:
            data = read(f"boards/{board}/{name}")
            (board_dir / name).write_bytes(data)
            inputs[board][name] = hashlib.sha256(data).hexdigest()
        (ws / "deliverables" / board).mkdir(parents=True)

    initial = prompt_text(read("prompts/initial.md"))
    board_list = "\n".join(f"- `{board}`" for board in run["boards"])
    initial = (initial.replace("{RUN_ID}", run["run_id"])
               .replace("{BOARD_COUNT}", str(len(run["boards"]))).replace("{BOARD_LIST}", board_list))
    if run.get("minutes") is not None:          # a run prepared under the fixed-time protocol (v2)
        initial = initial.replace("{MINUTES}", str(run["minutes"]))
    if run.get("ceiling_minutes") is not None:
        initial = initial.replace("{CEILING_HOURS}", f"{run['ceiling_minutes'] / 60:g}")
    head, _, _ = initial.partition(MARKER)
    prompt = (head.rstrip() + "\n\n" + prompt_text(supplement).strip() + "\n").encode("utf-8")
    (ws / "PROMPT.md").write_bytes(prompt)
    (ws / ".tools.md").write_bytes(supplement)
    return {
        "initial_prompt_sha256": hashlib.sha256(prompt).hexdigest(),
        "continue_prompt_sha256": hashlib.sha256(read("prompts/continue.md")).hexdigest(),
        "tools_sha256": hashlib.sha256(supplement).hexdigest(),
        "inputs_sha256": inputs,
    }
