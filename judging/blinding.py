"""Build a judge's copy of a submission. All grading uses the original bytes."""

from __future__ import annotations

import io
import json
import posixpath
import re
import struct
import unicodedata
import zipfile
from pathlib import Path, PurePosixPath


PRESENTATION_VERSION = 2

# Underscores and hyphens delimit provenance in filenames, library nicknames,
# project properties and command names. Ordinary words such as "bare" and
# hardware identifiers such as KCT-123 are not standalone tool identifiers.
MARKER = re.compile(
    r"(?<![a-z0-9])(?:"
    r"run--[a-f0-9]{8,64}|(?:runs?|test)[-_][a-z0-9][a-z0-9._-]*?[-_](?:bare|base|kct|kicad[-_]tools)|"
    r"claude(?:[- ](?:code|opus|fable|sonnet|haiku))?(?:[- ]v?\d+(?:\.\d+)*)?|"
    r"anthropic|openai(?:[- ](?:astra|sol))?|chatgpt|gpt-?[1-9](?:\.\d+)*o?"
    r"(?:[-_](?:astra|sol|codex|mini|nano|turbo|pro))*|codex|gemini|"
    r"google deepmind|kicad[-_]tools|circuit[-_]skills|kicad[-_]happy|kct(?![-_]\d)"
    r")(?![a-z0-9])", re.I | re.ASCII)
MODEL_CREDIT = re.compile(
    r"(\b(?:(?:generated|created|written|produced|authored)\s+(?:with|by)\s+|(?:model|agent)\s*:\s*))"
    r"(?:opus|fable|astra|sol)(?:[- ]v?\d+(?:\.\d+)*)?\b", re.I)
# Only a byline at the start of a narrative line (or a source comment) can
# contain an unknown author. A clause or sentence after it can carry findings.
BYLINE = re.compile(
    r"^([ \t]*(?P<comment>//+|[#;*>]+|--)?[ \t]*(?:generated|created|written|produced)"
    r"[ \t]+(?:with|by)[ \t]+)([^\r\n]+?)(?=[;,|]|:[ \t]|\.[ \t]|[ \t]+[-–—]+[ \t]+|"
    r"[ \t]+(?:with|after|for|using|on|from|and[ \t]+(?:verified|checked|found))\b|[ \t]*\r?$)", re.I | re.M)
NARRATIVE = {".md", ".txt", ".rpt", ".log", ".stderr"}
SOURCE_CODE = {".py", ".sh", ".bash", ".c", ".cpp", ".h", ".hpp", ".js", ".ts", ".rb", ".rs"}
ALIAS = re.compile(r"reviewitem\d+", re.I | re.ASCII)
GENERATOR = re.compile(r'(\(generator(?:_version)?\s+)(?:"(?:\\.|[^"\\])*"|[^\s()]+)(\s*\))')
TOOL_VERSION = re.compile(r'("(?:kicad[-_]tools|kct)[-_]version"\s*:\s*)"[^"]*"', re.I)
BANNER_VERSION = re.compile(r'(?<![a-z0-9])(kicad[-_]tools|kct)(\s+v?\d+\.\d+(?:\.\d+)+)\b', re.I)
# Narrow self-report wording from submitted status and decision documents.
# Common instructions, component descriptions and uses of "toolkit" in general
# prose do not imply a benchmark condition.
CHECK_ATTRIBUTION = re.compile(
    r"\btoolkit(?=\s*:\s*\d+\s+errors?\b|\s+(?:waived[- ]error|errors?|findings?|"
    r"manufacturing\s+(?:findings?|gates?)|reports?|checks?|sign[- ]off|JLCPCB\s+check)\b)", re.I)
# Recognize the benchmark's deliverables/<board>/ convention. Restrict the
# generic form to filesystem paths so URLs and unrelated prose survive.
ROOT = r'(?:/(?:Users|home|tmp|private|work|workspace|sub|mnt)/|[A-Za-z]:[/\\]|~/)'
WORKSPACE = re.compile(r'(?<![a-zA-Z0-9:/])' + ROOT +
                       r'''[^\s"'<>|`]*?deliverables[/\\](?P<folder>[^/\\\s"'<>|`]+)[/\\]''', re.I)
SOURCE = re.compile(r'(\(source\s+")((?:\\.|[^"\\])*)("\s*\))|(<source>)([^<]*)(</source>)')
BOARD_FOLDER = re.compile(r"[0-9]{2}-[a-z0-9][a-z0-9-]*")
ABSOLUTE = re.compile(r'^(?:/|[A-Za-z]:[/\\]|\\\\|~/)')
BINARY_SUFFIXES = {".pdf", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".gz", ".bz2",
                   ".xz", ".7z", ".stpz", ".fcstd"}
BINARY_CONTROLS = re.compile(rb"[\x00-\x08\x0b\x0e-\x1f\x7f]")
JSON_STRING = re.compile(r'"(?:\\.|[^"\\])*"')
JSON_SOURCE = re.compile(r'("(?:source|source_file)"\s*:\s*)(' + JSON_STRING.pattern + ')')
JSON_SUFFIXES = {".json", ".kicad_pro", ".kicad_prl", ".gbrjob"}


def safe_path(name: str) -> tuple[str, ...]:
    """A portable relative member path; never interpret archive names on disk."""
    parts = name.split("/")
    if (not name or any(not p or p.endswith((" ", ".")) for p in parts)
            or any(ord(c) < 32 for c in name) or "\\" in name or ":" in name):
        raise ValueError(f"unsafe artifact path: {name!r}")
    return tuple(parts)


def content_text(name: str, raw: bytes) -> str | None:
    if (Path(name).suffix.lower() in BINARY_SUFFIXES or BINARY_CONTROLS.search(raw)
            or raw.startswith((b"%PDF-", b"\x89PNG", b"PK\x03\x04", b"\xd0\xcf\x11\xe0"))):
        return None
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


def members(archive: zipfile.ZipFile):
    # A ZIP can contain duplicate files and file/directory conflicts. Reject
    # these before rewriting, along with symlinks and unsafe member paths.
    seen = set()
    directories = set()
    files = set()
    for item in archive.infolist():
        name = item.orig_filename.removesuffix("/")
        parts = safe_path(name)
        key = tuple(unicodedata.normalize("NFC", p).casefold() for p in parts)
        if (key in seen or (key in directories and not item.is_dir())
                or any(key[:i] in files for i in range(1, len(key)))):
            raise ValueError(f"ambiguous ZIP member: {name!r}")
        if (item.external_attr >> 16) & 0o170000 == 0o120000:
            raise ValueError(f"unsupported ZIP symlink: {name!r}")
        seen.add(key)
        directories.update(key[:i] for i in range(1, len(key)))
        if not item.is_dir():
            files.add(key)
        yield item, name


class Blinder:
    """One substitution per identity across filenames, archives, CAD and reports."""

    def __init__(self, source: Path, board_id: str | None = None):
        self.source = source
        self.board_id = board_id or next((name for name in (source.name, source.parent.name)
                                          if BOARD_FOLDER.fullmatch(name)), None)
        found, reserved = set(), set()
        archive_paths = []

        def collect(value):
            found.update(m[0].casefold() for m in MARKER.finditer(value))
            reserved.update(m[0].casefold() for m in ALIAS.finditer(value))

        def scan(name, raw):
            collect(name)
            if name.lower().endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                    entries = list(members(archive))
                    archive_paths.append([member for _, member in entries])
                    for item, member in entries:
                        if item.is_dir():
                            collect(member)
                        else:
                            scan(member, archive.read(item))
            else:
                value = content_text(name, raw)
                if value is not None:
                    collect(value)

        self.paths = sorted(source.rglob("*"))
        self.source_names = set()
        for path in self.paths:
            name = path.relative_to(source).as_posix()
            safe_path(name)
            if path.is_symlink() or not (path.is_dir() or path.is_file()):
                raise ValueError(f"unsupported artifact file: {name!r}")
            if path.is_file():
                self.source_names.add(name)
                scan(name, path.read_bytes())
            else:
                collect(name)
        self.aliases = {}
        number = 1
        for marker in sorted(found):
            while f"reviewitem{number}" in reserved:
                number += 1
            self.aliases[marker] = f"reviewitem{number}"
            number += 1
        # Preserve distinct original paths on case-insensitive judge volumes.
        self._unique(path.relative_to(source).as_posix() for path in self.paths)
        for names in archive_paths:
            self._unique(names)

    def _identifiers(self, text):
        return MARKER.sub(lambda m: self.aliases.get(m[0].casefold(), "redacted"), text)

    def name(self, relative: str) -> str:
        safe_path(relative)
        return self._identifiers(relative)

    def _unique(self, names):
        destinations = {}
        for name in names:
            parts = safe_path(name)
            for i in range(1, len(parts) + 1):
                original = "/".join(parts[:i])
                target = unicodedata.normalize("NFC", self.name(original)).casefold()
                if target in destinations and destinations[target] != original:
                    raise ValueError(f"ambiguous judge paths: {destinations[target]!r}, {original!r}")
                destinations[target] = original

    def _workspace_folder(self, folder):
        if folder in (".", ".."):
            return "source"
        if folder == self.board_id or (self.board_id is None and BOARD_FOLDER.fullmatch(folder)):
            return "."
        # A sibling output directory is an alternate search location. Keep
        # it distinct from the same basename in this board's directory.
        return "../" + folder

    def _source_path(self, path, relative):
        if not ABSOLUTE.match(path):
            return path
        normalized = re.sub(r"[/\\]+", "/", path)
        location = re.search(r"/deliverables/([^/]+)/(.*)$", normalized, re.I)
        folder = "."
        if location:
            folder = self._workspace_folder(location[1])
            target = location[2]
        else:
            # For arbitrary source roots retain the longest submitted suffix.
            parts = normalized.strip("/").split("/")
            target = parts[-1]
            for i in range(len(parts)):
                candidate = "/".join(parts[i:])
                if candidate in self.source_names:
                    target = candidate
                    break
        if not target:
            return ""
        if any(part in ("", ".", "..") for part in target.split("/")):
            target = posixpath.basename(normalized)
            if target in ("", ".", ".."):
                return "source"
        return posixpath.relpath(posixpath.join(folder, target), posixpath.dirname(relative) or ".")

    def text(self, value: str, relative: str = "") -> str:
        """Mask explicit attribution in text. Relative references resolve from this file."""
        base = posixpath.dirname(relative) or "."

        def source(m):
            start, path, end = (m[1], m[2], m[3]) if m[1] else (m[4], m[5], m[6])
            return start + self._source_path(path, relative) + end

        value = SOURCE.sub(source, value)
        value = MODEL_CREDIT.sub(r"\1redacted", value)
        value = WORKSPACE.sub(lambda m: posixpath.relpath(self._workspace_folder(m["folder"]), base) + "/", value)
        value = TOOL_VERSION.sub(lambda m: m[1] + '"redacted"', value)
        value = BANNER_VERSION.sub(r"\1", value)
        return self._identifiers(value)

    def data(self, name: str, raw: bytes) -> bytes:
        """Transform one file without interpreting opaque bytes as text."""
        if name.lower().endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(raw)) as source:
                entries = list(members(source))
                self._unique(member for _, member in entries)
                # Plain ZIPs with identical names and contents remain exactly
                # as submitted. Unknown header data can carry provenance.
                changed = (bool(source.comment) or raw[-22:-18] != b"PK\x05\x06"
                           or min((i.header_offset for i, _ in entries), default=0) != 0)
                mapped = []
                for item, member in entries:
                    target = self.name(member)
                    original = source.read(item)
                    data = self.data(member, original) if not item.is_dir() else b""
                    local_extra_size = struct.unpack_from("<H", raw, item.header_offset + 28)[0]
                    changed |= bool(item.comment or item.extra or local_extra_size or target != member or data != original)
                    mapped.append((target + ("/" if item.is_dir() else ""), data))
            if not changed:
                return raw
            result = io.BytesIO()
            with zipfile.ZipFile(result, "w") as output:
                for target, data in mapped:
                    info = zipfile.ZipInfo(target)
                    info.compress_type = zipfile.ZIP_DEFLATED
                    output.writestr(info, data)
            return result.getvalue()

        value = content_text(name, raw)
        if value is None:
            return raw
        suffix = PurePosixPath(name).suffix.lower()
        if suffix in JSON_SUFFIXES:
            # Decode individual JSON strings for escaped paths. Preserve the
            # original numeric tokens, whitespace and order of diagnostic facts.
            # Some submitted checkers append plain warning lines after a valid
            # JSON object. Preserve the JSON and the complete diagnostic tail.
            start = len(value) - len(value.lstrip("\ufeff \r\n\t"))
            def check_keys(pairs):
                seen = {}
                for key, _ in pairs:
                    display = self.text(key, name)
                    if display in seen and seen[display] != key:
                        raise ValueError(f"ambiguous judge JSON keys in {name!r}: {seen[display]!r}, {key!r}")
                    seen[display] = key

            try:
                _, end = json.JSONDecoder(object_pairs_hook=check_keys).raw_decode(value, start)
            except json.JSONDecodeError:
                return self.text(value, name).encode("utf-8")
            value, tail = value[:end], self.text(value[end:], name)
            value = TOOL_VERSION.sub(lambda m: m[1] + '"redacted"', value)

            def json_source(m):
                original = json.loads(m[2])
                path = self._source_path(original, name)
                return m[1] + json.dumps(path, ensure_ascii=False) if path != original else m[0]

            value = JSON_SOURCE.sub(json_source, value)

            def json_string(m):
                try:
                    token = json.loads(m[0])
                except ValueError:
                    return m[0]
                mapped = self.text(token, name)
                return json.dumps(mapped, ensure_ascii=False) if mapped != token else m[0]

            value = JSON_STRING.sub(json_string, value) + tail
        else:
            value = self.text(value, name)
            if suffix.startswith(".kicad_") or suffix in {".net", ".sch", ".brd"}:
                value = GENERATOR.sub(r'\1"redacted"\2', value)
            if suffix in NARRATIVE or suffix in SOURCE_CODE:
                value = BYLINE.sub(lambda m: m[1] + "redacted" if suffix in NARRATIVE or m["comment"]
                                   else m[0], value)
            if suffix in NARRATIVE:
                value = CHECK_ATTRIBUTION.sub(
                    lambda m: "Design check" if m[0][0].isupper() else "design-check", value)
            if suffix in {".md", ".txt"}:
                value = re.sub(r"(?im)^co-authored-by:[^\r\n]*", "[redacted]", value)
        return value.encode("utf-8")

    def copy_deliverable(self, destination: Path):
        if destination.resolve().is_relative_to(self.source.resolve()):
            raise ValueError("judge copy must be outside the submitted directory")
        destination.mkdir(parents=True, exist_ok=False)
        for path in self.paths:
            name = path.relative_to(self.source).as_posix()
            target = destination / self.name(name)
            if path.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(self.data(name, path.read_bytes()))
