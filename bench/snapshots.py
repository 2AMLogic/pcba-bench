"""Timed snapshots of a run's deliverables/, kept as commits in a bare repository outside the workspace.

Each snapshot is one commit whose tree is deliverables/ and whose subject is `t=<seconds since start>`.
Git stores unchanged boards once, so a long run stays small. `bench/finish` copies the history into
this repository as refs/snapshots/<run-id>, and `bench/curve` grades it (PROTOCOL.md §4).
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

# Neutral identity: snapshot history must not name the operator or the agent (blinding).
IDENTITY = {"GIT_AUTHOR_NAME": "pcba-bench", "GIT_AUTHOR_EMAIL": "snapshots@pcba-bench.invalid",
            "GIT_COMMITTER_NAME": "pcba-bench", "GIT_COMMITTER_EMAIL": "snapshots@pcba-bench.invalid"}


def store_path(runs_dir: Path, run_id: str) -> Path:
    return runs_dir / f".{run_id}" / "snapshots.git"


def _git(store: Path, tree: Path, *args: str) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(IDENTITY, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    return subprocess.run(["git", f"--git-dir={store}", f"--work-tree={tree}", *args],
                          env=env, capture_output=True, text=True)


def take(workspace: Path, store: Path, elapsed_s: float) -> str | None:
    """Commit the current deliverables/. Returns the commit, or None when nothing changed."""
    tree = workspace / "deliverables"
    if not store.is_dir():
        store.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-q", "--bare", "-b", "snapshots", str(store)], check=True)
    # A file the agent is writing at this instant may be caught half-written; the next
    # snapshot corrects it, and the final one is taken after the session has ended.
    added = _git(store, tree, "add", "-A", "--force", ".")
    if added.returncode:
        raise RuntimeError(f"snapshot failed: {added.stderr.strip()}")
    has_head = _git(store, tree, "rev-parse", "-q", "--verify", "HEAD").returncode == 0
    if has_head and _git(store, tree, "diff", "--cached", "--quiet").returncode == 0:
        return None
    done = _git(store, tree, "commit", "-q", "--allow-empty", "-m", f"t={int(elapsed_s)}")
    if done.returncode:
        raise RuntimeError(f"snapshot failed: {done.stderr.strip()}")
    return _git(store, tree, "rev-parse", "HEAD").stdout.strip()


def history(repo: Path, ref: str) -> list[dict]:
    """Snapshots oldest first: [{"t_s": int, "commit": sha}]. `repo` is a checkout or a bare store."""
    log = subprocess.run(["git", "-C", str(repo), "log", "--reverse", "--format=%H %s", ref, "--"],
                         capture_output=True, text=True)
    out = []
    for line in log.stdout.splitlines():
        sha, _, subject = line.partition(" ")
        if subject.startswith("t=") and subject[2:].isdigit():
            out.append({"t_s": int(subject[2:]), "commit": sha})
    return out
