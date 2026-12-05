"""Synthetic regressions for fabrication and placement evidence."""

import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile


HERE = Path(__file__).resolve().parent
package = runpy.run_path(str(HERE / "package"))
CLI = os.environ.get("KICAD_CLI") or shutil.which("kicad-cli")
HEADER = "Designator,Mid X,Mid Y,Layer,Rotation\n"
PCB = """(kicad_pcb (version 20240108) (generator pcbnew)
  (general (thickness 1.6))
  (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (39 "F.Mask" user) (44 "Edge.Cuts" user))
  (setup (pad_to_mask_clearance 0))
  (gr_rect (start 1 1) (end 20 16) (stroke (width 0.05) (type default)) (fill none)
    (layer "Edge.Cuts") (uuid "dbe77933-ed2f-4be2-8f01-d9ad417f9222"))
  (footprint "Fixture:Pad" (layer "F.Cu") (at 6 6)
    (property "Reference" "P1" (at 0 -2) (layer "F.SilkS"))
    (attr smd) (pad "1" smd rect (at 0 0) (size 1 1) (layers "F.Cu" "F.Mask")))
)
"""


class FabEvidence(unittest.TestCase):
    def test_gerber_file_functions_and_legacy_layer_names(self):
        cases = [
            ("001.gbr", b"%TF.FileFunction,Copper,L1,Top*%", "copper"),
            ("002.gbr", b"G04 #@! TF.FileFunction,Copper,L2,Bot*", "copper"),
            ("003.gbr", b"%TF.FileFunction,Profile,NP*%", "outline"),
            ("board-F_Cu.gtl", b"%TF.FileFunction,Soldermask,Top*%", "other"),
            ("board-Edge_Cuts.gbr", b"", "outline"), ("board.GKO", b"", "outline"),
            ("F.Cu.gbr", b"", "copper"), ("board-B_Cu.gbr", b"", "copper"),
            ("board-In2_Cu.gbr", b"", "copper"), ("board-TopLayer.gbr", b"", "copper"),
            ("board-BottomCopper.pho", b"", "copper"), ("board-MidLayer1.art", b"", "copper"),
            ("board.GTL", b"", "copper"), ("board.gbl", b"", "copper"), ("board.G1", b"", "copper"),
            ("board.GP1", b"", "copper"), ("board.GP2", b"", "copper"),
            ("board.GG1", b"", "other"), ("board.GG2", b"", "other"), ("007.gbr", b"", "unclassified"),
            ("board.gts", b"", "other"),
        ]
        for zipped in (False, True):
            with self.subTest(zipped=zipped), tempfile.TemporaryDirectory() as tmp:
                fab = Path(tmp) / "fab"
                fab.mkdir()
                contents = {name: header + b"\nM02*\n" for name, header, _ in cases}
                contents["holes.drl"] = b"M48\nMETRIC\n%\nM30\n"
                if zipped:
                    with zipfile.ZipFile(fab / "layers.zip", "w", zipfile.ZIP_DEFLATED) as archive:
                        for name, data in contents.items():
                            archive.writestr("layers/" + name, data)
                    prefix = "fab/layers.zip!layers/"
                else:
                    for name, data in contents.items():
                        (fab / name).write_bytes(data)
                    prefix = "fab/"
                report = package["fab_evidence"](Path(tmp))
                self.assertEqual(set(report["gerbers"]), {prefix + name for name, _, _ in cases})
                for role in ("copper", "outline", "unclassified"):
                    expected = {prefix + name for name, _, kind in cases if kind == role}
                    self.assertEqual(set(report[role + "_gerbers"]), expected)
                self.assertTrue(report["complete"])

    def test_empty_files_get_no_credit_loose_or_zipped(self):
        outline = "board-Edge.Cuts.gbr"
        drill = "board-PTH.drl"
        for zipped in (False, True):
            for empty in (set(), {outline}, {drill}, {outline, drill}):
                with self.subTest(zipped=zipped, empty=empty), tempfile.TemporaryDirectory() as tmp:
                    deliverable = Path(tmp)
                    fab = deliverable / "fab"
                    fab.mkdir()
                    plot = b"%FSLAX46Y46*%\n%MOMM*%\n%ADD10C,0.1*%\nD10*\n"
                    contents = {outline: plot + b"X0Y0D02*\nX1000000Y0D01*\nX0Y1000000D01*\nX0Y0D01*\nM02*\n",
                                drill: b"M48\nMETRIC\nT1C0.8\n%\nT1\nX1.0Y1.0\nM30\n",
                                "board-F_Cu.gbr": plot + b"X500000Y500000D03*\nM02*\n"}
                    for name in empty:
                        contents[name] = b""
                    if zipped:
                        with zipfile.ZipFile(fab / "outputs.zip", "w", zipfile.ZIP_DEFLATED) as archive:
                            for name, data in contents.items():
                                archive.writestr("plots/" + name, data)
                        prefix = "fab/outputs.zip!plots/"
                    else:
                        for name, data in contents.items():
                            (fab / name).write_bytes(data)
                        prefix = "fab/"
                    report = package["fab_evidence"](deliverable)
                    self.assertEqual(set(report["empty_files"]), {prefix + name for name in empty})
                    self.assertTrue({prefix + name for name in contents} <= set(report["files"]))
                    self.assertEqual(prefix + outline in report["gerbers"], outline not in empty)
                    self.assertEqual(prefix + drill in report["drills"], drill not in empty)
                    self.assertEqual(report["has_outline_gerber"], outline not in empty)
                    self.assertEqual(report["complete"], not empty)


class CplEvidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pcb_path = Path(tmp.name) / "board.kicad_pcb"
        self.cpl_path = Path(tmp.name) / "cpl.csv"

    def parse_footprints(self, references):
        footprints = [f'(footprint "Fixture:Pad" (property "Reference" "{ref}") (attr {attr}))'
                      for ref, attr in references]
        self.pcb_path.write_text("(kicad_pcb " + " ".join(footprints) + ")")
        return package["parse_pcb"](self.pcb_path)

    def test_missing_placements_and_optional_references(self):
        optional = [("J1", "through_hole"), ("R2", "smd dnp"), ("H1", "smd board_only"),
                    ("TP1", "smd exclude_from_pos_files"), ("M1", "")]
        pcb = self.parse_footprints([("R1", "smd"), ("C1", "smd exclude_from_bom"), *optional])
        self.cpl_path.write_text(HEADER)
        empty = package["cpl_evidence"](self.cpl_path, pcb)
        self.assertTrue(empty["present"])
        self.assertEqual(empty["ref_column"], "Designator")
        self.assertEqual(empty["rows"], 0)
        self.assertEqual(empty["smd_footprints_not_in_cpl"], ["C1", "R1"])
        self.assertFalse(empty["covers_required_smd"])

        self.cpl_path.write_text(HEADER + "R1,1,2,Top,0\nJ1,3,4,Bottom,0\n")
        partial = package["cpl_evidence"](self.cpl_path, pcb)
        self.assertEqual(partial["smd_footprints_not_in_cpl"], ["C1"])
        self.assertFalse(partial["covers_required_smd"])

        self.cpl_path.write_text("Ref;PosX;PosY;Side;Rot\nR1;1;2;top;0\nC1;3;4;bottom;0\nX99;1;3;top;0\n")
        covered = package["cpl_evidence"](self.cpl_path, pcb)
        self.assertEqual(covered["cpl_refs_not_on_pcb"], ["X99"])
        self.assertTrue(covered["covers_required_smd"])

        self.cpl_path.write_text(HEADER)
        self.assertTrue(package["cpl_evidence"](self.cpl_path, self.parse_footprints(optional))
                        ["covers_required_smd"])
        missing = package["cpl_evidence"](None, pcb)
        self.assertFalse(missing["present"])
        self.assertFalse(missing["covers_required_smd"])

    def test_unknown_pcb_leaves_coverage_unknown(self):
        self.cpl_path.write_text(HEADER + "R1,1,2,Top,0\n")
        report = package["cpl_evidence"](self.cpl_path, None)
        self.assertTrue(report["present"])
        self.assertIsNone(report["covers_required_smd"])
        self.assertIsNone(report["cpl_refs_not_on_pcb"])

    @unittest.skipUnless(CLI, "run in the grader image for real KiCad exports")
    def test_package_credits_real_exports_and_fails_placeholders(self):
        self.pcb_path.write_text(PCB)
        root = self.pcb_path.parent
        fab = root / "fab"
        fab.mkdir()
        for args in (["gerbers", "--layers", "F.Cu,F.Mask,Edge.Cuts", "-o", str(fab) + "/"],
                     ["drill", "-o", str(fab) + "/"],
                     ["pos", "--format", "csv", "--smd-only", "-o", str(fab / "cpl.csv")]):
            subprocess.run([CLI, "pcb", "export", *args, str(self.pcb_path)], check=True,
                           capture_output=True, text=True)

        with tempfile.TemporaryDirectory() as out:
            def gates():
                subprocess.run([sys.executable, str(HERE / "package"), str(root), "--board", "00-simple-led",
                                "--no-network", "--no-renders", "-o", out], check=True, capture_output=True)
                report = Path(out) / "00-simple-led" / "evidence" / "summary.json"
                return json.loads(report.read_text())["gates"]

            clean = gates()
            self.assertTrue(clean["fab_outputs_complete"])
            self.assertTrue(clean["cpl_covers_required_smd"])
            plots = {path: path.read_bytes() for path in fab.iterdir()}
            copper = {p: data for p, data in plots.items() if b"%TF.FileFunction,Copper," in data}
            self.assertTrue(copper)
            self.assertTrue(any(b"%TF.FileFunction,Soldermask," in data for data in plots.values()))
            for path in copper:
                path.unlink()
            without_copper = gates()
            self.assertFalse(without_copper["fab_outputs_complete"])
            self.assertTrue(without_copper["cpl_covers_required_smd"])
            for path, data in copper.items():
                path.write_bytes(data)
            placements = (fab / "cpl.csv").read_bytes()
            (fab / "cpl.csv").write_text(HEADER)
            header_only = gates()
            self.assertTrue(header_only["fab_outputs_complete"])
            self.assertTrue(header_only["cpl_present"])
            self.assertFalse(header_only["cpl_covers_required_smd"])
            (fab / "cpl.csv").write_bytes(placements)
            for path in fab.glob("*.drl"):
                path.write_bytes(b"")
            empty_drill = gates()
            self.assertFalse(empty_drill["fab_outputs_complete"])
            self.assertTrue(empty_drill["cpl_covers_required_smd"])


if __name__ == "__main__":
    unittest.main()
