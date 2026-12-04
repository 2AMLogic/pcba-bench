"""Exercise nickname-only parity findings using actual KiCad symbols, footprints and DRC."""

import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
import uuid

try:
    import pcbnew
except ImportError:
    pcbnew = None


PACKAGE = Path(__file__).with_name("package")
STOCK = Path("/usr/share/kicad/footprints")
ITEM = "TestPoint_THTPad_1.0x1.0mm_Drill0.5mm"
SHEET = "ec61ec59-ae48-460a-975c-e1d50dfb29b1"
FONT = "(effects (font (size 1.27 1.27)))"


def property_text(name, value):
    return f'(property "{name}" "{value}" (at 0 0 0) {FONT})'


@unittest.skipUnless(pcbnew and pcbnew.Version() == "10.0.6" and STOCK.is_dir(),
                     "requires the pinned Linux KiCad 10.0.6 image and its stock libraries")
class FootprintParity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "deliverable"
        self.source.mkdir()
        self.board = pcbnew.BOARD()
        self.symbols = []

    def add(self, ref, pcb_id=ITEM, schematic_id="TestPoint:" + ITEM, change=None):
        index = len(self.symbols) + 1
        symbol = str(uuid.uuid5(uuid.NAMESPACE_URL, ref))
        included = "yes" if change == "bom" else "no"  # The stock test point is excluded from the BOM.
        self.symbols.append(f'''
          (symbol (lib_id "Fixture:Probe") (at {index * 12.7} 25.4 0) (unit 1)
            (in_bom {included}) (on_board yes) (dnp no) (uuid "{symbol}")
            {property_text("Reference", ref)} {property_text("Value", "Probe")} {property_text("Footprint", schematic_id)}
            (pin "1" (uuid "{uuid.uuid5(uuid.NAMESPACE_URL, ref + '-pin')}"))
            (instances (project "board" (path "/{SHEET}" (reference "{ref}") (unit 1)))))
          (no_connect (at {index * 12.7} 25.4) (uuid "{uuid.uuid5(uuid.NAMESPACE_URL, ref + '-nc')}"))''')
        fp = pcbnew.FootprintLoad(str(STOCK / "TestPoint.pretty"), ITEM)
        library, _, item = pcb_id.rpartition(":")
        fp.SetFPID(pcbnew.LIB_ID(library, item))
        fp.SetPath(pcbnew.KIID_PATH("/" + symbol))
        fp.SetValue("Probe")
        fp.SetReference(ref)
        fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(index * 5), pcbnew.FromMM(10)))
        fp.SetOrientationDegrees(90)
        self.board.Add(fp)
        pad = next(iter(fp.Pads()))
        if change == "size":
            size = pad.GetSize()
            pad.SetSize(pcbnew.VECTOR2I(size.x + pcbnew.FromMM(0.3), size.y))
        if change == "drill":
            diameter = pcbnew.FromMM(0.8)
            pad.SetDrillSize(pcbnew.VECTOR2I(diameter, diameter))
        if change == "bottom":
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        if change == "silkscreen":
            mark = next(shape for shape in fp.GraphicalItems() if shape.GetLayer() == pcbnew.F_SilkS)
            mark.Move(pcbnew.VECTOR2I(pcbnew.FromMM(0.3), 0))
        return fp.m_Uuid.AsString()

    def package(self):
        sch = f'''(kicad_sch (version 20250114) (generator eeschema) (uuid "{SHEET}") (paper "A4")
          (lib_symbols (symbol "Fixture:Probe" (in_bom yes) (on_board yes)
            {property_text("Reference", "TP")} {property_text("Value", "Probe")}
            (symbol "Probe_1_1" (pin passive line (at 0 0 0) (length 2.54)
              (name "P" {FONT}) (number "1" {FONT})))))
          {" ".join(self.symbols)} (sheet_instances (path "/" (page "1"))))'''
        (self.source / "board.kicad_sch").write_text(sch)
        pcbnew.SaveBoard(str(self.source / "board.kicad_pcb"), self.board)
        out = self.root / "packs"
        subprocess.run([sys.executable, str(PACKAGE), str(self.source), "--board", "00-simple-led",
                        "-o", str(out), "--no-network", "--no-renders"], check=True, capture_output=True)
        ev = out / "00-simple-led" / "evidence"
        return json.loads((ev / "summary.json").read_text()), json.loads((ev / "drc_fab.json").read_text())

    def test_unchanged_stock_geometry_on_both_sides(self):
        top = self.add("TP1")
        bottom = self.add("TP2", change="bottom")
        summary, raw = self.package()
        self.assertGreaterEqual(summary["package_version"], 4)
        self.assertEqual(summary["gates"]["schematic_parity_errors"], 0)
        self.assertEqual(summary["gates"]["footprint_nickname_matches_info"], 2)
        warnings = [v for v in raw["schematic_parity"] if v["type"] == "footprint_symbol_mismatch"]
        self.assertEqual({v["items"][0]["uuid"] for v in warnings}, {top, bottom})
        verified = summary["verified_footprint_nicknames"]
        self.assertEqual({(v["reference"], v["uuid"]) for v in verified}, {("TP1", top), ("TP2", bottom)})
        self.assertTrue(all(v["schematic_footprint"] == "TestPoint:" + ITEM for v in verified))

        # Identical geometry cannot exempt an error-severity ID finding.
        for warning in warnings:
            warning["severity"] = "error"
        compare = runpy.run_path(str(PACKAGE))["verified_footprint_nicknames"]
        net = {"components": {r: "TestPoint:" + ITEM for r in ("TP1", "TP2")}}
        self.assertEqual(compare(raw, self.source / "board.kicad_pcb", net, "10.0.6", []), [])

    def test_only_proven_nickname_omissions_are_demoted(self):
        allowed = self.add("TP1", change="bom")
        self.add("TP2", change="size")
        self.add("TP3", change="drill")
        self.add("TP4", pcb_id="Other:" + ITEM)
        self.add("TP5", pcb_id="DifferentItem")
        self.add("TP6", schematic_id="MissingLibrary:" + ITEM)
        self.add("TP7", pcb_id="MissingItem", schematic_id="TestPoint:MissingItem")
        self.add("TP8", change="silkscreen")
        summary, raw = self.package()
        verified = summary["verified_footprint_nicknames"]
        self.assertEqual([(v["reference"], v["uuid"]) for v in verified], [("TP1", allowed)])
        warnings = [v for v in raw["schematic_parity"] if v["type"] == "footprint_symbol_mismatch"]
        self.assertEqual(len(warnings), 9)
        self.assertTrue(any("bill of materials" in v["description"] and v["items"][0]["uuid"] == allowed
                            for v in warnings))
        self.assertEqual(summary["gates"]["footprint_nickname_matches_info"], 1)
        self.assertEqual(summary["gates"]["schematic_parity_errors"], 8)
        for ref in ("TP2", "TP3", "TP8"):
            self.assertIn(f"KiCad found differences between {ref} and stock footprint TestPoint:{ITEM}.",
                          summary["notes"])
        self.assertIn(f"Stock footprint MissingLibrary:{ITEM} is unavailable for TP6.", summary["notes"])


if __name__ == "__main__":
    unittest.main()
