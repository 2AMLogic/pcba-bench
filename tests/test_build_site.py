"""Tests for scripts/build-site.py and scripts/build-site.sh."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import tomllib
import unittest
import xml.etree.ElementTree as ET

REPO = Path(__file__).resolve().parents[1]


def extract_embedded_json(index_html: str) -> dict:
    match = re.search(
        r'<script\s+id="pcba-bench-data"\s+type="application/json">(.*?)</script>',
        index_html,
        re.S,
    )
    if not match:
        raise AssertionError("Missing <script id=\"pcba-bench-data\" type=\"application/json\"> in index.html")
    raw = match.group(1).replace("<\\/", "</")
    return json.loads(raw)


class BuildSiteTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp_root = Path(tmp.name).resolve()

    def test_build_script_generates_complete_accurate_dist_from_repo(self) -> None:
        out_dir = self.tmp_root / "dist-a"
        proc = subprocess.run(
            [str(REPO / "scripts" / "build-site.sh"), "--out-dir", str(out_dir)],
            cwd=REPO,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=f"build-site.sh failed:\n{proc.stdout}\n{proc.stderr}")

        for expected in (
            "index.html",
            "404.html",
            "styles.css",
            "app.js",
            "assets/brand/2am.webp",
            "assets/brand/owl-hero.webp",
            "assets/brand/owl-hero-blink.webp",
        ):
            self.assertTrue((out_dir / expected).is_file(), f"Missing {expected} in output dir")

        # Determinism check: a second build produces byte-identical output
        out_dir_b = self.tmp_root / "dist-b"
        subprocess.run(
            [sys.executable, str(REPO / "scripts" / "build-site.py"), "--out-dir", str(out_dir_b)],
            cwd=REPO,
            capture_output=True,
            text=True,
            check=True,
        )
        for name in ("index.html", "404.html", "styles.css", "app.js"):
            self.assertEqual(
                (out_dir / name).read_bytes(),
                (out_dir_b / name).read_bytes(),
                f"Non-deterministic output in {name}",
            )

        index_html = (out_dir / "index.html").read_text(encoding="utf-8")
        not_found_html = (out_dir / "404.html").read_text(encoding="utf-8")
        data = extract_embedded_json(index_html)
        html_without_json = re.sub(
            r'<script\s+id="pcba-bench-data"\s+type="application/json">.*?</script>',
            "",
            index_html,
            flags=re.S,
        )

        # Verify all 10 boards match boards/*/ ground truth
        repo_board_dirs = sorted(p for p in (REPO / "boards").iterdir() if (p / "board.toml").is_file())
        self.assertEqual(len(repo_board_dirs), 10)
        self.assertEqual(len(data["boards"]), len(repo_board_dirs))

        for folder, b_entry in zip(repo_board_dirs, data["boards"], strict=True):
            btoml = tomllib.loads((folder / "board.toml").read_text(encoding="utf-8"))
            reqs = tomllib.loads((folder / "requirements.toml").read_text(encoding="utf-8")).get("requirement", [])
            self.assertEqual(b_entry["id"], btoml["id"])
            self.assertEqual(b_entry["title"], btoml["title"])
            self.assertEqual(b_entry["max_layers"], btoml["max_layers"])
            self.assertEqual(b_entry["requirement_count"], len(reqs))
            self.assertTrue(b_entry["brief_html"], f"Empty brief_html for {folder.name}")
            # Server-rendered HTML body also includes every board short ID and title
            self.assertIn(btoml["id"], html_without_json)
            self.assertIn(btoml["title"], html_without_json)

        # Verify all scored rows in results/rows/*.json are accurately embedded
        repo_rows = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((REPO / "results" / "rows").glob("*.json"))]
        embedded_runs = data["v3_full"]["runs"] + [
            r for grp in data["v3_abbreviated"] for r in grp["runs"]
        ] + data["v2_archived"]["runs"]
        self.assertEqual(len(embedded_runs), len(repo_rows))

        by_run_id = {r["run_id"]: r for r in embedded_runs}
        for raw_row in repo_rows:
            rid = raw_row["run_id"]
            self.assertIn(rid, by_run_id)
            emb = by_run_id[rid]
            self.assertAlmostEqual(emb["suite_score"], float(raw_row["suite_score"]), places=2)
            self.assertEqual(emb["manufacturable_count"], int(raw_row["manufacturable_count"]))
            self.assertIn(emb["model"], html_without_json)

        # Verify unjudged runs never enter scored leaderboards
        scored_ids = set(by_run_id)
        unjudged_ids = {
            r["run_id"]
            for grp in data["unjudged"]["groups"]
            for r in grp["runs"]
        }
        self.assertTrue(scored_ids.isdisjoint(unjudged_ids))

        # Verify 6-part rubric, 3-vendor panel, and 8/8 selftest mutations
        self.assertEqual(len(data["judging"]["rubric"]), 6)
        self.assertEqual(sum(c["weight"] for c in data["judging"]["rubric"]), 100)
        self.assertEqual(len(data["judging"]["panel"]), 3)
        self.assertEqual(len(data["judging"]["selftest"]), 8)

        # Header & navigation links check
        for required_link in (
            "https://2amlogic.com",
            "https://kicad-tools.org",
            "https://github.com/2AMLogic/pcba-bench",
            "https://github.com/2AMLogic/kicad-tools",
        ):
            self.assertIn(required_link, index_html)
        self.assertIn("https://github.com/2AMLogic/pcba-bench", not_found_html)

    def test_hygiene_palette_and_no_broken_placeholders(self) -> None:
        out_dir = self.tmp_root / "dist-hygiene"
        subprocess.run(
            [sys.executable, str(REPO / "scripts" / "build-site.py"), "--out-dir", str(out_dir)],
            cwd=REPO,
            capture_output=True,
            text=True,
            check=True,
        )

        palette_tokens = (
            "#0b0e13",
            "#10141b",
            "#161b24",
            "#232a36",
            "#8d97a5",
            "#c6cdd6",
            "#ffa028",
            "#cc7d1a",
            "#3ee0e8",
            "#2aa8b0",
            "#ff4d4d",
        )
        css_text = (out_dir / "styles.css").read_text(encoding="utf-8").lower()
        for hex_color in palette_tokens:
            self.assertIn(hex_color, css_text, f"Missing brand palette token {hex_color} in styles.css")

        # Hard cuts only: zero CSS transition declarations or purple gradients
        self.assertIsNone(re.search(r"\btransition(?:-[a-z]+)?\s*:", css_text))
        for banned_color in ("purple", "violet", "indigo", "#8b5cf6", "#a855f7", "linear-gradient"):
            self.assertNotIn(banned_color, css_text)

        for name in ("index.html", "404.html", "styles.css", "app.js"):
            content = (out_dir / name).read_text(encoding="utf-8")
            no_json = re.sub(
                r'<script\s+id="pcba-bench-data"\s+type="application/json">.*?</script>',
                "",
                content,
                flags=re.S,
            )
            self.assertIsNone(re.search(r"\{\{\s*[A-Za-z0-9_]+\s*\}\}", content), f"Unreplaced placeholder in {name}")
            if name.endswith(".html"):
                self.assertNotIn("{{", no_json, f"Unreplaced placeholder in {name}")
                self.assertNotIn("}}", no_json, f"Unreplaced placeholder in {name}")
            self.assertNotIn("rjwalters", content.lower(), f"Forbidden personal repo reference in {name}")
            self.assertNotIn("no latency", content.lower(), f"Forbidden tagline in {name}")
            self.assertNotIn("\u2014", content, f"Forbidden em-dash in {name}")
            self.assertNotIn("/Users/", content, f"Leaked local macOS path in {name}")

    def test_plot_pairs_bare_with_each_toolkit_in_the_same_harness_and_dataset(self) -> None:
        for tracks, expected_pairs in (
            (("bare", "kicad-tools"), 1),
            (("bare", "kicad-tools-cli"), 1),
            (("bare", "kicad-tools", "kicad-tools-cli"), 2),
            (("kicad-tools", "kicad-tools-cli"), 0),
        ):
            with self.subTest(tracks=tracks):
                synth = self.tmp_root / "+".join(tracks)
                board = synth / "boards" / "00-test"
                board.mkdir(parents=True)
                (board / "board.toml").write_text('id = "00-test"\n', encoding="utf-8")
                rows_dir = synth / "results" / "rows"
                rows_dir.mkdir(parents=True)

                conditions = [(track, "a", None) for track in tracks]
                # Neither bare run is a match for the toolkit runs above.
                conditions.extend([("bare", "b", None), ("bare", "a", 60)])
                for i, (track, harness, minutes) in enumerate(conditions, start=1):
                    row = {
                        "run_id": f"run-{i}",
                        "model": "test-model",
                        "harness": harness,
                        "track": track,
                        "minutes": minutes,
                        "cost_usd": i,
                        "suite_score": 10 * i,
                        "manufacturable_count": 0,
                        "boards": {"00-test": {"attempted": True, "score": 10 * i}},
                    }
                    (rows_dir / f"run-{i}.json").write_text(json.dumps(row), encoding="utf-8")

                out = synth / "dist"
                subprocess.run(
                    [
                        sys.executable, str(REPO / "scripts" / "build-site.py"),
                        "--repo-root", str(synth), "--templates-dir", str(REPO / "site"),
                        "--out-dir", str(out),
                    ],
                    capture_output=True, text=True, check=True,
                )
                html = (out / "index.html").read_text(encoding="utf-8")
                match = re.search(r'<svg id="pareto-svg".*?</svg>', html, re.S)
                self.assertIsNotNone(match, "Missing initial plot")
                svg = ET.fromstring(match[0])
                lines = svg.findall('line[@stroke-dasharray="4 3"]')
                self.assertEqual(len(lines), expected_pairs)
                if expected_pairs:
                    bare = svg.find('g[@data-combo-key="test-model|a|bare|None"]/circle')
                    self.assertIsNotNone(bare)
                    starts = {(line.get("x1"), line.get("y1")) for line in lines}
                    self.assertEqual(starts, {(bare.get("cx"), bare.get("cy"))})
                    # Each run has a distinct cost. The top vertex of each toolkit
                    # marker gives its x coordinate on the cost axis.
                    toolkits = svg.findall('g[@class="plot-node"]/polygon')
                    self.assertCountEqual(
                        [line.get("x2") for line in lines],
                        [marker.attrib["points"].split(",")[0] for marker in toolkits],
                    )

    def test_defaults_to_v3_and_computes_pareto_tiers_when_v3_runs_exist(self) -> None:
        synth = self.tmp_root / "synth-repo"
        for bname in ("00-alpha", "01-beta"):
            bdir = synth / "boards" / bname
            bdir.mkdir(parents=True)
            (bdir / "board.toml").write_text(
                f'schema = 1\nid = "{bname}"\ntitle = "Board {bname}"\nmax_layers = 2\ndifficulty_hint = "low"\n',
                encoding="utf-8",
            )
            (bdir / "BRIEF.md").write_text(f"# Board {bname}\n\n## Purpose\n\nTest brief for {bname}.\n", encoding="utf-8")
            (bdir / "requirements.toml").write_text(
                'schema = 1\n[[requirement]]\nid = "R1"\ncategory = "electrical"\nmust = true\ntext = "Works."\nevidence = "ERC."\n',
                encoding="utf-8",
            )

        (synth / "results" / "rows").mkdir(parents=True)
        (synth / "results" / "prices.toml").write_text(
            '[models."m-fast"]\ninput = 1.0\ncache_read = 0.1\ncache_write = 1.0\noutput = 10.0\n'
            '[models."m-best"]\ninput = 2.0\ncache_read = 0.2\ncache_write = 2.0\noutput = 20.0\n'
            '[models."m-dom"]\ninput = 2.0\ncache_read = 0.2\ncache_write = 2.0\noutput = 20.0\n',
            encoding="utf-8",
        )

        def mk_row(rid: str, model: str, score: float, mfr: int, mins: float, out_tok: int, limit=None, att_second=True):
            return {
                "run_id": rid,
                "harness": "codex-cli",
                "model": model,
                "track": "bare",
                "minutes": limit,
                "suite_score": score,
                "manufacturable_count": mfr,
                "boards": {
                    "00-alpha": {"score": score, "manufacturable": mfr >= 1, "attempted": True},
                    "01-beta": {"score": score if att_second else 0.0, "manufacturable": mfr >= 2, "attempted": att_second},
                },
                "judged_at": "2026-12-20",
                "elapsed_minutes": mins,
                "tool_minutes": 5.0,
                "tokens": out_tok,
                "tokens_by_model": {model: {"input": 0, "cache_read": 0, "cache_write": 0, "output": out_tok}},
                "end_reason": "declared_done",
            }

        for r in (
            mk_row("run--v3fast", "m-fast", 80.0, 2, 25.0, 500_000),
            mk_row("run--v3best", "m-best", 96.0, 2, 90.0, 2_000_000),
            mk_row("run--v3dom", "m-dom", 75.0, 1, 60.0, 1_000_000),
            mk_row("run--v3bail", "m-bail", 48.0, 1, 5.0, 50_000, att_second=False),
            mk_row("run--v2old", "m-fast", 70.0, 1, 60.0, 400_000, limit=60),
        ):
            (synth / "results" / "rows" / f"{r['run_id']}.json").write_text(json.dumps(r), encoding="utf-8")

        out_dir = self.tmp_root / "dist-synth"
        subprocess.run(
            [
                sys.executable,
                str(REPO / "scripts" / "build-site.py"),
                "--repo-root",
                str(synth),
                "--out-dir",
                str(out_dir),
                "--templates-dir",
                str(REPO / "site"),
            ],
            cwd=REPO,
            capture_output=True,
            text=True,
            check=True,
        )
        data = extract_embedded_json((out_dir / "index.html").read_text(encoding="utf-8"))
        self.assertEqual(data["meta"]["default_view"], "v3")
        tiers = {c["model"]: c["front_label"] for c in data["v3_full"]["combos"]}
        self.assertEqual(tiers["m-best"], "F1")
        self.assertEqual(tiers["m-fast"], "F1")
        self.assertEqual(tiers["m-dom"], "F2")
        self.assertEqual(tiers["m-bail"], "incomplete")
        self.assertEqual(len(data["v2_archived"]["combos"]), 1)


if __name__ == "__main__":
    unittest.main()
