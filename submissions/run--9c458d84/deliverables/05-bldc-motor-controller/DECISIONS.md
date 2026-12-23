# 05 Sensored BLDC motor controller: decisions and status

**Status: NOT manufacturable. The PCB is unfinished. Do not order it.**

## What exists

- `board.kicad_sch` (+ `board.kicad_pro`, `board.kicad_dru`): the schematic. `kct erc` = 0 errors, 3 warnings.
- `board.kicad_pcb`: an unfinished layout, created from the schematic, placed, and partly routed. Board size is within 70 x 90 mm, 4-layer stackup per the project.
- `fab/`: Gerbers, BOM, CPL, manifest and project zip exported from the current `board.kicad_pcb` with `kct export --mfr jlcpcb --skip-drc --skip-erc`. They are included for traceability only. They do not describe a finished board.
- `fab/bom_jlcpcb.csv`: 35 lines, every line has an LCSC number (taken from the schematic). The THT parts (R40 0.1 ohm, RV1 potentiometer, J1-J5 terminal blocks and headers) are listed for hand soldering or placement; check the placement list before using them.
- `lib/`: empty. No custom symbols or footprints.

## Measured state (current PCB)

- Nets: 73 total, 21 complete, **52 incomplete**, 0 unrouted-without-pads.
- KiCad DRC (`kicad-cli pcb drc --refill-zones`): **736 violations** and 193 unconnected items. Main types: silkscreen overlap and silkscreen over copper (~200 each), shorting items (93), courtyard overlap (91), solder-mask bridges (89), THT pad inside courtyard (33).
- Routing was not closed. The build run was stopped, and a helper that was building this board did not finish. Its last checkpoints are unverified and were not promoted to the deliverable.

## Design choices (not verified beyond the BOM and ERC)

- The schematic contains the parts listed in `fab/bom_jlcpcb.csv`: a fuse (F1), a TVS (D2), bulk capacitors, three regulators (L7812 U1, AMS1117-5.0 U2, AMS1117-3.3 U3), three IR2104 gate drivers (U6-U8), six Si2318CDS MOSFETs (Q1H-Q3L), an LMV331 comparator (U4), an STM32F103C8T6 (U5) and five connectors (J1-J5).
- I did not verify the wiring of reverse-polarity protection, sense-resistor trip threshold, bootstrap, dead-time, fault shutdown, or Hall pull-ups. Those need a netlist review before any claim is made about them.
- The regulator thermal and current figures and the 1 A copper sizing were not calculated.

## Known gaps (honest list)

1. PCB routing is incomplete (52 nets) and DRC is far from clean (736 violations). Fabrication is not possible as delivered.
2. Silkscreen, courtyard and mask issues were not addressed.
3. Exposed-pad thermal relief and copper widths for 1 A peak were not checked on the layout.
4. The gate-drive bootstrap, dead-time, and fault shutdown paths are not validated.
5. No firmware, no measurements, no thermal test.
6. The CPL inherits the unfinished placement and has not been checked against the JLCPCB placement preview.
