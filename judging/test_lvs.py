"""Regression tests for schematic connectivity that has no PCB pad-net assignment."""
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


PACKAGE = Path(__file__).resolve().with_name("package")
grader = runpy.run_path(str(PACKAGE))
SIGNAL = {("J1", "1"), ("J2", "1")}
RETURN = {("J1", "2"), ("J2", "2")}


class LvsAssignments(unittest.TestCase):
    def compare(self, nets, pads):
        components = {ref: "" for nodes in nets.values() for ref, _ in nodes}
        pcb = {"footprints": [{"ref": ref} for ref in pads], "pad_nets": pads}
        return grader["lvs"]({"components": components, "nets": nets}, pcb)

    def test_required_nets_without_any_assigned_pad(self):
        nets = {"/SIG": SIGNAL, "/RET": RETURN}
        pcb = {ref: {"1": None, "2": None} for ref in ("J1", "J2")}
        report = self.compare(nets, pcb)
        self.assertFalse(report["matches"])
        self.assertEqual(report["net_mismatches"], 2)
        self.assertEqual(report["unassigned_nets"], [
            {"net": "/RET", "pads": ["J1.2", "J2.2"]},
            {"net": "/SIG", "pads": ["J1.1", "J2.1"]}])
        self.assertEqual(report["pads_missing_on_pcb"], [])
        self.assertEqual(report["split_nets"], [])

        pcb["J1"]["1"] = pcb["J2"]["1"] = "on-board-signal"
        report = self.compare(nets, pcb)
        self.assertFalse(report["matches"])
        self.assertEqual(report["net_mismatches"], 1)
        self.assertEqual(report["unassigned_nets"], [{"net": "/RET", "pads": ["J1.2", "J2.2"]}])

    def test_connected_split_and_merged_partitions(self):
        nets = {"/SIG": SIGNAL, "/RET": RETURN}
        for signal, ret in [("/SIG", "/RET"), ("renamed-A", "renamed-B")]:
            with self.subTest(signal=signal, ret=ret):
                pcb = {ref: {"1": signal, "2": ret} for ref in ("J1", "J2")}
                self.assertTrue(self.compare(nets, pcb)["matches"])
        pcb = {"J1": {"1": None, "2": "B"}, "J2": {"1": "A", "2": "B"}}
        report = self.compare(nets, pcb)
        self.assertFalse(report["matches"])
        self.assertEqual(report["unassigned_nets"], [])
        self.assertEqual([n["net"] for n in report["split_nets"]], ["/SIG"])

        pcb["J1"]["1"] = pcb["J2"]["1"] = pcb["J1"]["2"]
        report = self.compare(nets, pcb)
        self.assertFalse(report["matches"])
        self.assertEqual(report["merged_nets"][0]["schematic_nets"], ["/RET", "/SIG"])

    def test_empty_and_single_node_nets(self):
        report = self.compare({"zero": set(), "single": {("TP1", "1")}}, {"TP1": {"1": None}})
        self.assertTrue(report["matches"])
        self.assertEqual(report["unassigned_nets"], [])

    def test_no_connect_exemption_requires_every_pin_to_be_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "board.net"
            for second_type, matches in [("passive", False), ("", False), ("no_connect", True)]:
                with self.subTest(second_type=second_type):
                    pintype = f'(pintype "{second_type}")' if second_type else ""
                    path.write_text(f'''(export (components (comp (ref "J1")) (comp (ref "J2")))
                        (nets (net (name "unconnected-(J1-Pad1)")
                          (node (ref "J1") (pin "1") (pintype "passive+no_connect"))
                          (node (ref "J2") (pin "1") {pintype}))))''')
                    net = grader["parse_netlist"](path)
                    pcb = {"footprints": [{"ref": "J1"}, {"ref": "J2"}],
                           "pad_nets": {"J1": {"1": None}, "J2": {"1": None}}}
                    self.assertEqual(grader["lvs"](net, pcb)["matches"], matches)


def schematic():
    """SIG joins two pin stacks. RET joins ordinary pins. The third stack has a no-connect flag."""
    def uid(name):
        return str(uuid.uuid5(uuid.NAMESPACE_DNS, "pcba-bench-lvs:" + name))

    font = "(effects (font (size 1.27 1.27)))"
    pins = [("1", "GND", 0, "power_in"), ("2", "GND", 0, "passive"), ("3", "R", -5.08, "passive")]
    library_pins = " ".join(
        f'(pin {kind} line (at 0 {y} 0) (length 2.54) (name "{name}" {font}) (number "{pin}" {font}))'
        for pin, name, y, kind in pins)
    elements = []
    for ref, x, y, on_board in [("J1", 25.4, 25.4, "yes"), ("J2", 50.8, 25.4, "yes"),
                                ("U1", 25.4, 50.8, "yes"), ("X1", 50.8, 50.8, "no")]:
        pin_ids = " ".join(f'(pin "{pin}" (uuid "{uid(ref+pin)}"))' for pin, *_ in pins)
        elements.append(f'''(symbol (lib_id "Fixture:Port") (at {x} {y} 0) (unit 1) (in_bom yes)
          (on_board {on_board}) (dnp no) (uuid "{uid(ref)}")
          (property "Reference" "{ref}" (at 0 0 0) {font})
          (property "Value" "Port" (at 0 0 0) {font}) {pin_ids}
          (instances (project "board" (path "/{uid('sheet')}" (reference "{ref}") (unit 1)))))''')
    for name, y in [("SIG", 25.4), ("RET", 30.48), ("OFFBOARD", 55.88)]:
        elements.append(f'''(wire (pts (xy 25.4 {y}) (xy 50.8 {y})) (stroke (width 0) (type default))
          (uuid "{uid('wire'+name)}")) (label "{name}" (at 25.4 {y} 0) {font} (uuid "{uid(name)}"))''')
    return f'''(kicad_sch (version 20250114) (generator eeschema) (uuid "{uid('sheet')}") (paper "A4")
      (lib_symbols (symbol "Fixture:Port" (in_bom yes) (on_board yes)
        (property "Reference" "J" (at 0 0 0) {font}) (property "Value" "Port" (at 0 0 0) {font})
        (symbol "Port_1_1" {library_pins}))) {" ".join(elements)}
      (no_connect (at 25.4 50.8) (uuid "{uid('no-connect')}")) (sheet_instances (path "/" (page "1"))))'''


@unittest.skipUnless(pcbnew and pcbnew.Version() == "10.0.6", "requires pinned KiCad 10.0.6")
class PinnedLvsAssignments(unittest.TestCase):
    def test_package_gates_and_kicad_no_connects(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            sch = source / "board.kicad_sch"
            sch.write_text(schematic())
            netfile = root / "export.net"
            subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr",
                            "-o", str(netfile), str(sch)], check=True, capture_output=True)
            net = grader["parse_netlist"](netfile)
            self.assertNotIn("X1", net["components"])
            self.assertEqual(net["nets"]["/OFFBOARD"], {("U1", "3")})
            self.assertEqual([net["nets"][name] for name in net["no_connect_nets"]],
                             [{("U1", "1"), ("U1", "2")}])
            for assigned in (False, True):
                with self.subTest(assigned=assigned):
                    board = pcbnew.BOARD()
                    signal = pcbnew.NETINFO_ITEM(board, "renamed-A")
                    ret = pcbnew.NETINFO_ITEM(board, "renamed-B")
                    board.Add(signal)
                    board.Add(ret)
                    for ref in ("J1", "J2", "U1"):
                        fp = pcbnew.FOOTPRINT(board)
                        fp.SetReference(ref)
                        board.Add(fp)
                        for number in ("1", "2", "3"):
                            pad = pcbnew.PAD(fp)
                            pad.SetNumber(number)
                            fp.Add(pad)
                            if assigned and ref != "U1":
                                pad.SetNet(ret if number == "3" else signal)
                    pcbnew.SaveBoard(str(source / "board.kicad_pcb"), board)
                    out = root / "packs"
                    subprocess.run([sys.executable, str(PACKAGE), str(source), "--board", "00-simple-led",
                                    "-o", str(out), "--no-network", "--no-renders"], check=True, capture_output=True)
                    evidence = out / "00-simple-led" / "evidence"
                    report = json.loads((evidence / "lvs.json").read_bytes())
                    summary = json.loads((evidence / "summary.json").read_bytes())
                    self.assertEqual(summary["package_version"], grader["PACKAGE_VERSION"])
                    self.assertEqual(report["matches"], assigned)
                    self.assertEqual(summary["gates"]["lvs_matches"], assigned)
                    self.assertEqual([n["net"] for n in report["unassigned_nets"]],
                                     [] if assigned else ["/RET", "/SIG"])
                    self.assertEqual(report["missing_on_pcb"], [])


if __name__ == "__main__":
    unittest.main()
