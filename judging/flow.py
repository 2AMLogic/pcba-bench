"""Shared helpers for the git-native submit -> judge -> finalize flow (JUDGING.md)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
BASE_IMAGE = os.environ.get("PCBA_BENCH_GRADER_IMAGE") or "pcba-bench/base"
JUDGE_RUNS = Path(os.environ.get("PCBA_BENCH_JUDGE_RUNS", Path.home() / "pcba-bench-judging"))
# bom_evidence adds these fields to the cached LCSC lookup for each BOM line.
BOM_ROW_FIELDS = {"lcsc", "refs", "footprints", "package_vs_footprint"}


@dataclass(frozen=True)
class CatalogSnapshot:
    """Keep the original cache bytes and the responses expected in the board evidence."""

    data: bytes
    parts: dict
    sha256: str


def frozen_catalog() -> CatalogSnapshot | None:
    path = os.environ.get("PCBA_BENCH_LCSC_SNAPSHOT")
    expected = os.environ.get("PCBA_BENCH_LCSC_SHA256")
    if path is None:
        if expected is not None:
            sys.exit("PCBA_BENCH_LCSC_SHA256 requires PCBA_BENCH_LCSC_SNAPSHOT")
        return None
    try:
        data = Path(path).expanduser().read_bytes()
        parts = json.loads(data.decode("utf-8"))
    except (OSError, ValueError) as exc:
        sys.exit(f"Cannot read PCBA_BENCH_LCSC_SNAPSHOT as JSON ({type(exc).__name__})")
    if not isinstance(parts, dict) or any(
        not re.fullmatch(r"C\d{2,9}", code) or not isinstance(entry, dict)
        or entry.get("status") not in ("found", "not_found")
        or not BOM_ROW_FIELDS.isdisjoint(entry)
        or (entry.get("package") is not None and not isinstance(entry["package"], str))
        for code, entry in parts.items()
    ):
        sys.exit("Invalid LCSC snapshot: expected cached found/not_found records keyed by LCSC code")
    digest = hashlib.sha256(data).hexdigest()
    if expected is not None and digest != expected.lower():
        sys.exit("LCSC snapshot does not match PCBA_BENCH_LCSC_SHA256")
    return CatalogSnapshot(data, parts, digest)


def check_catalog(judge: str, meta: dict, snapshot: CatalogSnapshot | None) -> None:
    if meta and meta.get("lcsc_snapshot_sha256") != (snapshot.sha256 if snapshot else None):
        sys.exit(f"LCSC snapshot differs from {judge}'s metadata. Use the same snapshot for every seat and finalization.")


def strip_comment(text: str) -> str:
    return re.sub(r"<!--.*?-->\s*", "", text, count=1, flags=re.S)


def panel() -> dict:
    return tomllib.loads((HERE / "panel.toml").read_text())


def judge_entry(vendor: str) -> dict:
    j = next((j for j in panel()["judge"] if j["vendor"] == vendor), None)
    if j is None:
        sys.exit(f"no judge {vendor!r} in judging/panel.toml")
    return j


def submission_dir(run_id: str) -> Path:
    d = REPO / "submissions" / run_id
    if not (d / "deliverables").is_dir() or not (d / "run.json").is_file():
        sys.exit(f"{d} is not a submission (no deliverables/ or run.json); is the run branch checked out?")
    return d


def attempted(run_id: str) -> list[str]:
    return json.loads((submission_dir(run_id) / "run.json").read_text()).get("attempted", [])


def git(*args: str, check: bool = True) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], check=check, capture_output=True, text=True).stdout.strip()


def commit(paths: list[Path], message: str) -> None:
    """Neutral, script-authored commit: no agent or tool trailers (blinding)."""
    git("add", "--", *[str(p.relative_to(REPO)) for p in paths])
    if subprocess.run(["git", "-C", str(REPO), "diff", "--cached", "--quiet"]).returncode == 0:
        print("nothing to commit")
        return
    git("commit", "-m", message)


def have_grader_image(local: bool) -> bool:
    """Whether grading uses the image: not --local, and docker and the image are present."""
    return bool(not local and shutil.which("docker") and subprocess.run(
        ["docker", "image", "inspect", BASE_IMAGE], capture_output=True).returncode == 0)


def run_grader(run_id: str, out_root: Path, local: bool = False, *,
               snapshot: CatalogSnapshot | None = None) -> dict[str, Path]:
    """Build an evidence pack per attempted board, in the pinned grader container.

    Falls back to the host's kicad-cli only with --local (the summary notes record the
    version). Returns {board: <out_root>/<board>/}.
    """
    out_root.mkdir(parents=True, exist_ok=True)
    if snapshot is None:
        snapshot = frozen_catalog()
    sub = submission_dir(run_id)
    boards = attempted(run_id)
    if not boards:
        return {}
    have_image = have_grader_image(local)
    if not have_image and not local:
        sys.exit(f"grader image {BASE_IMAGE} not found; build it (container/README.md) or pass --local")
    if snapshot:
        # Replace an old cache without modifying another file through a symlink or hard link.
        with tempfile.TemporaryDirectory(dir=out_root) as tmp:
            staged = Path(tmp) / ".parts-cache.json"
            staged.write_bytes(snapshot.data)
            staged.replace(out_root / staged.name)
    if have_image:
        offline = " --no-network" if snapshot else ""
        loop = " && ".join(f"package /sub/deliverables/{b} --board {b} -o /out{offline}" for b in boards)
        cmd = ["docker", "run", "--rm", "--platform", "linux/amd64",
               "-v", f"{sub}:/sub:ro", "-v", f"{out_root}:/out"]
        # Older pinned packagers rewrite their cache even offline. Give the guest a private working copy.
        with (tempfile.TemporaryDirectory(prefix="pcba-lcsc-") if snapshot else nullcontext()) as tmp:
            if snapshot:
                working = Path(tmp) / ".parts-cache.json"
                working.write_bytes(snapshot.data)
                working.chmod(0o666)  # Its private host directory is mounted by file for the guest kicad user.
                cmd += ["--network", "none", "-v", f"{working}:/out/.parts-cache.json"]
            p = subprocess.run([*cmd, BASE_IMAGE, "bash", "-c", loop], capture_output=True, text=True)
        failed = p.returncode != 0
    else:
        failed, p = False, None
        for b in boards:
            p = subprocess.run([sys.executable, str(HERE / "package"), str(sub / "deliverables" / b),
                                "--board", b, "-o", str(out_root), *(["--no-network"] if snapshot else [])],
                               capture_output=True, text=True)
            failed |= p.returncode != 0
    bundles = {b: out_root / b for b in boards}
    missing = [b for b, d in bundles.items() if not (d / "evidence" / "summary.json").is_file()]
    if failed or missing:
        tail = (p.stdout[-2000:] + "\n" + p.stderr[-2000:]) if p else ""
        sys.exit(f"grader failed for {missing or boards}:\n{tail}")
    if snapshot:
        if (out_root / ".parts-cache.json").read_bytes() != snapshot.data:
            sys.exit("The frozen LCSC snapshot changed during grading")
        for board, bundle in bundles.items():
            evidence = json.loads((bundle / "evidence" / "bom_resolution.json").read_bytes())
            for item in evidence.get("items", []):
                code = item.get("lcsc") or ""
                if re.fullmatch(r"C\d{2,9}", code):
                    if code not in snapshot.parts:
                        sys.exit(f"Frozen LCSC snapshot has no response for {code} on {board}")
                    lookup = {key: value for key, value in item.items() if key not in BOM_ROW_FIELDS}
                    if lookup != snapshot.parts[code]:
                        sys.exit(f"Grader BOM evidence differs from the frozen LCSC response for {code} on {board}")
            summary_path = bundle / "evidence" / "summary.json"
            summary = json.loads(summary_path.read_bytes())
            summary["lcsc_snapshot_sha256"] = snapshot.sha256
            summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
    return bundles


def kct_version() -> str | None:
    """Version of the kicad-tools `kct` first on PATH, or None."""
    exe = shutil.which("kct")
    if not exe:
        return None
    out = subprocess.run([exe, "--version"], capture_output=True, text=True).stdout
    m = re.search(r"(\d+\.\d+\.\d+)", out)
    return m.group(1) if m else None


def load_json(path: Path) -> dict:
    return json.loads(path.read_text()) if path.is_file() else {}
