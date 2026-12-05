# 00-simple-led — Decisions

## Assumptions
- LED colour/package not specified: chose a red 0805 SMD LED (Nationstar NCD0805R1, LCSC C84256), Vf ≈ 2.0 V typ, 20 mA continuous rating.
- Board shape: 20 mm × 15 mm rectangle (within the 25 × 20 mm limit). No mounting holes (out of scope).
- Power connector: 1×2 2.54 mm vertical through-hole pin header (LCSC C2337), hand-solderable; pin 1 = +5 V, pin 2 = GND.

## Design
- Circuit: J1.1 (+5 V) → R1 330 Ω → D1 anode; D1 cathode → GND (J1.2).
- LED current: (5 V − 2.0 V) / 330 Ω = 9.1 mA, slightly below the 10 mA target, well within the LED's 20 mA rating. Resistor dissipation 27 mW (0603, 100 mW rated).
- No regulator; input feeds the LED circuit directly (R5).
- 2-layer board (only F.Cu actually used for routing; back copper empty). Track width 0.4 mm, clearance 0.2 mm (JLCPCB standard: ≥0.127 mm / ≥0.127 mm).
- All parts on the front side (R10). Silkscreen marks "+5V" and "GND" next to the header pins (R4).

## Verification
- ERC: 0 errors. DRC (JLCPCB-compatible rules, with schematic parity check): 0 errors, 0 unconnected, 0 parity issues. See `drc.rpt`.
- Fab outputs in `fab/`: Gerbers (F/B copper, mask, silk, paste, Edge.Cuts), Excellon drill (PTH/NPTH) and drill maps, `bom.csv` with LCSC numbers, `cpl.csv` (JLCPCB format, top side).

## Known gaps / honesty
- Schematic drawn with net labels on short pin stubs rather than point-to-point wires (functionally identical netlist; less pretty to read).
- LCSC part numbers were chosen from memory of common JLCPCB basic/extended parts and were not re-verified live against the catalog during this run; the header the headers are extended (not basic) parts.
- The cathode orientation on the PCB follows the KiCad LED_0805 footprint (pad 1 = cathode, marked by the silk bar).
