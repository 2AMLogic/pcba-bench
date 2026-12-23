"""Find and replace the operator's home directory and user name in an archived run (CLAUDE.md rule 1).

`bench/finish` lists the files that hold the home directory before it commits a run; `bench/publish`
replaces them.
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path


def text_of(data: bytes) -> str | None:
    """The file's text, or None when it is not UTF-8 text."""
    if b"\0" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def spellings(home: str) -> list[str]:
    r"""A home directory as a path, as a JSON string escapes its slashes (`\/Users\/name`: the same local
    path), and with dashes for slashes, as a harness names a directory after the path it ran in."""
    return [home, home.replace("/", r"\/"), home.replace("/", "-")]


def patterns(homes: list[str], users: list[str]) -> list[tuple[str, str]]:
    """Replacement rules: each home directory in every spelling, then each user name on its own."""
    rules = []
    for home in homes:
        path, escaped, dashes = spellings(home)
        rules += [(re.escape(path), "$HOME"), (re.escape(escaped), "$HOME")]
        rules.append((re.escape(dashes), f"{dashes.rsplit('-', 1)[0]}-<user>"))
    rules += [(rf"(?<![A-Za-z0-9]){re.escape(u)}(?![A-Za-z0-9])", "<user>") for u in users]
    return [(re.compile(p), repl) for p, repl in rules]


def scrub(out: Path, rules: list[tuple[re.Pattern, str]]) -> tuple[dict[str, int], list[str], list[str]]:
    """Replace in every text file under `out`; return (replacements per placeholder, text files
    that still match (broken escapes), and files left as they are)."""
    counts: dict[str, int] = {}
    leftovers, untouched = [], []
    for path in sorted(p for p in out.rglob("*") if p.is_file()):
        data = path.read_bytes()
        text = text_of(data)
        if text is None:
            untouched.append(path.relative_to(out).as_posix())
            continue
        for pattern, repl in rules:
            text, n = pattern.subn(repl, text)
            if n:
                counts[repl] = counts.get(repl, 0) + n
        if text.encode("utf-8") != data:
            path.write_bytes(text.encode("utf-8"))
        if any(pattern.search(text) for pattern, _ in rules):
            leftovers.append(path.relative_to(out).as_posix())
    return counts, leftovers, untouched


def leaks(out: Path, needles: list[str], paths: list[str] | None = None) -> list[str]:
    """Files or zip members that hold one of `needles`: those in `paths`, or every file under `out`
    when none are given. A `.zip` that cannot be read as one is searched as the plain file it is."""
    if paths is None:
        paths = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
    hits = []
    for rel in paths:
        path = out / rel
        data = path.read_bytes()
        blobs = [(rel, data)]
        if path.suffix == ".zip":
            try:
                with zipfile.ZipFile(path) as archive:
                    blobs = [(f"{rel}:{name}", archive.read(name)) for name in archive.namelist()]
            except (OSError, RuntimeError, zipfile.BadZipFile):
                pass
        hits += [name for name, blob in blobs if any(n.encode("utf-8") in blob for n in needles)]
    return hits
