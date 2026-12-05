"""Regressions for reviewer-visible paths, netlists, reports and archives."""

import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile

from blinding import Blinder

PACKAGE = Path(__file__).with_name("package")
CLI = os.environ.get("KICAD_CLI") or shutil.which("kicad-cli")
SCHEMATIC = """(kicad_sch (version 20250114) (generator eeschema)
  (uuid "b934d540-15ad-4795-b07a-ae0250535462") (paper "A4") (lib_symbols)
  (text "Check kct-only 91" (at 25.4 25.4 0) (effects (font (size 1.27 1.27)))
    (uuid "aafcc2a7-88c1-45c2-a4e0-41d887ed9480"))
  (sheet_instances (path "/" (page "1"))))"""
SCHEMATIC_PATH = "/Users/Example User/bench/runs-fable-bare/run--1234abcd/deliverables/00-simple-led/board.kicad_sch"


def archive(items, comment=b""):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as z:
        z.comment = comment
        for name, raw in items:
            z.writestr(name, raw)
    return output.getvalue()


class JudgeCopy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "source"
        self.source.mkdir()

    def put(self, path, data):
        dest = self.source / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data if isinstance(data, bytes) else data.encode())

    def test_links_issuer_paths_and_colliding_stems_share_one_mapping(self):
        table = '(lib (name "kct_custom") (uri "${KIPRJMOD}/lib/kct_custom.kicad_sym"))'
        sch = '(lib_id "kct_custom:Probe")'
        report = b'{"kicad_tools_version":"0.30.0","kct_rules":[2.000, false]}\r\n'
        files = {"sym-lib-table": table, "lib/kct_custom.kicad_sym": "Probe", "board.kicad_sch": sch}
        for path, data in files.items():
            self.put(path, data)
        self.put("evidence/kct-check.json", report)
        self.put("evidence/codex-check.json", "{}")
        self.put("evidence/reviewitem1-check.json", "{}")
        self.put("evidence/board.net", f'(export (design (source "{SCHEMATIC_PATH}")) (lib_id "kct_custom:Probe"))')
        self.put("evidence/netlist.xml", f'<source>{SCHEMATIC_PATH}</source>')
        self.put("evidence/extra.json", json.dumps({"source": r"C:\Users\Example User\private\board.kicad_sch"}))
        self.put("STATUS.md", "See [report](evidence/kct-check.json) for run--1234abcd. KCT-123 uses bare copper.")
        inner = archive([(p, x.encode()) for p, x in files.items()] + [("opaque.brd", b"\0kct\xfe")],
                        comment=b"made by kct")
        self.put("fab/kct-bundle.zip", archive([("kct-project.zip", inner)]))
        src_bytes = {p: p.read_bytes() for p in self.source.rglob("*") if p.is_file()}
        copy = self.root / "view"
        b = Blinder(self.source)
        b.copy_deliverable(copy)
        report_path = b.name("evidence/kct-check.json")
        self.assertIn(f"[report]({report_path})", (copy / "STATUS.md").read_text())
        self.assertIn("KCT-123 uses bare copper", (copy / "STATUS.md").read_text())
        self.assertNotIn("run--1234abcd", (copy / "STATUS.md").read_text())
        self.assertEqual(len({b.name(f"evidence/{t}-check.json") for t in ("kct", "codex", "reviewitem1")}), 3)
        transformed = (copy / report_path).read_bytes()
        self.assertIn(b'2.000, false', transformed)
        self.assertNotIn(b"0.30.0", transformed)
        self.assertTrue(transformed.endswith(b"\r\n"))
        for n in ("evidence/board.net", "evidence/netlist.xml", "evidence/extra.json"):
            value = (copy / n).read_text()
            self.assertIn("../board.kicad_sch", value)
            self.assertTrue((copy / n).parent.joinpath("../board.kicad_sch").is_file())
            for label in ("Users", "runs-fable-bare", "run--"):
                self.assertNotIn(label, value)
        lib = b.name("lib/kct_custom.kicad_sym")
        nick = Path(lib).stem
        self.assertIn(f'"{nick}:Probe"', (copy / "board.kicad_sch").read_text())
        self.assertIn(f'${{KIPRJMOD}}/{lib}', (copy / "sym-lib-table").read_text())
        self.assertTrue((copy / lib).is_file())
        with zipfile.ZipFile(copy / b.name("fab/kct-bundle.zip")) as z:
            with zipfile.ZipFile(io.BytesIO(z.read(b.name("kct-project.zip")))) as nested:
                self.assertEqual(nested.comment, b"")
                self.assertEqual(nested.read("opaque.brd"), b"\0kct\xfe")
                self.assertEqual(nested.read("sym-lib-table"), (copy / "sym-lib-table").read_bytes())
                self.assertEqual(nested.read(lib), (copy / lib).read_bytes())
        self.assertEqual(src_bytes, {p: p.read_bytes() for p in src_bytes})

    def test_mixed_checker_output_and_unmodified_archives(self):
        raw = (b'{"count":2.000,"blocking":false}\r\n'
               b'WARNING: missing /work/deliverables/00-simple-led/sidecar.json (3 violations)\r\n'
               b'alternate: /work/deliverables/output/sidecar.json\r\n')
        self.put("evidence/kct-check.json", raw)
        neutral = archive([("plots/board.drl", b"M48\r\nM30\r\n")])
        self.put("fab/neutral.zip", neutral)
        self.put("fab/commented.zip", archive([("board.drl", b"M30")], comment=b"kct release"))
        b = Blinder(self.source)
        visible = b.data("evidence/kct-check.json", raw)
        self.assertEqual(visible, b'{"count":2.000,"blocking":false}\r\n'
                         b'WARNING: missing ../sidecar.json (3 violations)\r\n'
                         b'alternate: ../../output/sidecar.json\r\n')
        self.assertEqual(b.data("fab/neutral.zip", neutral), neutral)
        commented = b.data("fab/commented.zip", (self.source / "fab/commented.zip").read_bytes())
        with zipfile.ZipFile(io.BytesIO(commented)) as z:
            self.assertEqual(z.comment, b"")
            self.assertEqual(z.read("board.drl"), b"M30")

    def test_generic_bylines_retain_findings_in_documents_and_comments(self):
        self.put("DECISIONS.md", "Created by Unlisted Designer\r\n"
                 "Generated with Unlisted Suite; DRC: 3 errors.\r\n"
                 "Written by Unlisted Team — 2 missing pads.\r\n"
                 "Produced by Unlisted Suite after 15 inspections.\r\n"
                 "Plated copper was produced by electrolysis.\r\n")
        self.put("export.py", "# Created by Unlisted Designer. Keep 42 pads.\n"
                 "value = 'Created by the reference plane'\n")
        b = Blinder(self.source)
        doc = b.data("DECISIONS.md", (self.source / "DECISIONS.md").read_bytes())
        self.assertNotIn(b"Unlisted", doc)
        for fact in (b"DRC: 3 errors", b"2 missing pads", b"15 inspections", b"produced by electrolysis"):
            self.assertIn(fact, doc)
        self.assertEqual(doc.count(b"\r\n"), 5)
        code = b.data("export.py", (self.source / "export.py").read_bytes())
        self.assertNotIn(b"Unlisted", code)
        self.assertIn(b"Keep 42 pads", code)
        self.assertIn(b"value = 'Created by the reference plane'", code)

    def test_targeted_narratives_and_geometry(self):
        self.put("board.kicad_pcb", '(kicad_pcb (generator pcbnew) (generator_version "10.0") '
                 '(property "KCT_PRESERVE_BOARD_RULES" "0") (net 5 "SOL") (xy 13.4 -0.001))')
        self.put("STATUS.md", "Toolkit: 120 errors, 133 warnings; verdict fail. Outstanding toolkit findings. "
                 "Toolkit waived-error counts are zero. Unresolved toolkit findings. Toolkit errors 0. "
                 "kct-only over-reporting: 39 warnings. The mechanic carried a toolkit and bare wire. "
                 "Created by Opus 5.5 — 3 warnings. A fable and an opus. GPT-6500 meter.")
        self.put("schematic.pdf", b"%PDF-1.4\nASCII-only stream with kct\n%%EOF")
        b = Blinder(self.source)
        status = b.data("STATUS.md", (self.source / "STATUS.md").read_bytes()).decode()
        for phrase in ("120 errors, 133 warnings; verdict fail", "waived-error counts are zero",
                       "errors 0", "39 warnings", "carried a toolkit and bare wire", "3 warnings",
                       "A fable and an opus. GPT-6500 meter"):
            self.assertIn(phrase, status)
        self.assertNotIn("toolkit findings", status.lower())
        self.assertNotIn("toolkit:", status.lower())
        self.assertNotIn("kct-only", status)
        self.assertNotIn("Opus 5.5", status)
        pcb = b.data("board.kicad_pcb", (self.source / "board.kicad_pcb").read_bytes())
        self.assertIn(b'(net 5 "SOL") (xy 13.4 -0.001)', pcb)
        self.assertIn(b'(generator "redacted")', pcb)
        self.assertIn(b'_PRESERVE_BOARD_RULES" "0"', pcb)
        self.assertEqual(b.data("schematic.pdf", (self.source / "schematic.pdf").read_bytes()),
                         (self.source / "schematic.pdf").read_bytes())

    def test_unsafe_or_ambiguous_paths_never_escape_or_overwrite(self):
        for paths in (["../outside"], ["/absolute"], ["C:/outside"], [r"dir\outside"],
                      ["keep/../overwrite"], ["a", "a/entry"], ["a/entry", "a"],
                      ["dup", "dup"], ["ab/file", "AB/file"], ["KCT/one", "kct/two"], ["café", "cafe\u0301"]):
            with self.subTest(paths=paths), warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                self.put("bad.zip", archive([(p, b"x") for p in paths]))
                with self.assertRaisesRegex(ValueError, r"unsafe|ambiguous"):
                    Blinder(self.source)
        (self.source / "bad.zip").unlink()
        self.put("sidecar.json", '{"kct_rules":1, "KCT_rules":2}')
        b = Blinder(self.source)
        with self.assertRaisesRegex(ValueError, "ambiguous judge JSON keys"):
            b.data("sidecar.json", (self.source / "sidecar.json").read_bytes())
        (self.source / "linked").symlink_to(self.root)
        with self.assertRaisesRegex(ValueError, "unsupported artifact"):
            Blinder(self.source)
        self.assertFalse((self.root / "outside").exists())

    @unittest.skipUnless(CLI and shutil.which("pdftotext"), "requires KiCad and Poppler")
    def test_official_package_maps_fab_evidence_and_renders_the_blinded_source(self):
        self.put("board.kicad_sch", SCHEMATIC)
        self.put("fab/kct-Copper.gtl", "%TF.FileFunction,Copper,L1,Top*%\nX123456Y789012D01*\n")
        self.put("fab/kct-Edges.gko", "%TF.FileFunction,Profile,NP*%\nM02*\n")
        self.put("fab/kct-archive.zip", archive([("kct-drills.drl", b"M48\nMETRIC\n%\nM30\n")]))
        b = Blinder(self.source)
        out = self.root / "packs"
        subprocess.run([sys.executable, str(PACKAGE), str(self.source), "--board", "00-simple-led",
                        "-o", str(out), "--no-network"], check=True, capture_output=True)
        pack = out / "00-simple-led"
        evidence = json.loads((pack / "evidence/fab.json").read_text())
        self.assertTrue(evidence["complete"])
        summary = json.loads((pack / "evidence/summary.json").read_text())
        self.assertEqual(summary["presentation_version"], 2)
        self.assertTrue(summary["gates"]["fab_outputs_complete"])
        for entry in evidence["files"]:
            file, _, member = entry.partition("!")
            path = pack / "deliverable" / file
            self.assertTrue(path.is_file())
            if member:
                with zipfile.ZipFile(path) as z:
                    self.assertIn(member, z.namelist())
        pdf = pack / "renders/schematic.pdf"
        page = subprocess.run(["pdftotext", str(pdf), "-"], check=True, capture_output=True, text=True).stdout
        self.assertIn(b.name("kct") + "-only 91", page)
        self.assertNotIn("kct", page.lower())
        self.assertEqual((self.source / "board.kicad_sch").read_text(), SCHEMATIC)


if __name__ == "__main__":
    unittest.main()
