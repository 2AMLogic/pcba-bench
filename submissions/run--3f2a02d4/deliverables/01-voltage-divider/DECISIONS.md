# 01-voltage-divider — design decisions

## Result
- KiCad 10.0.8 project: `board.kicad_pro`, `board.kicad_sch`, `board.kicad_pcb`. No custom symbols/footprints (`lib/` is empty; all parts from the KiCad system libraries).
- `kicad-cli sch erc`: 0 violations (`erc.json`).
- `kicad-cli pcb drc --schematic-parity --severity-all`: see `drc.json` (the on-disk report is from the final build).
- Fab: Gerbers (F/B Cu, Mask, Silk, Paste, Edge.Cuts) and Excellon drill `board.drl` in `fab/`.
- Assembly: `fab/bom.csv` (2 lines, both with LCSC part numbers), `fab/cpl.csv` (SMT parts only: R1, R2).

## Circuit
- Divider: `+5V` -> R1 (10 kΩ) -> `VOUT` -> R2 (10 kΩ) -> `GND`. Ratio = R2 / (R1 + R2) = 10k / 20k = 0.5, so 2.5 V nominal from 5 V.
- The ratio depends only on the resistor ratio; there are no active parts and no adjustment (R2).
- Input connector J1 (2-pin, 2.54 mm): pin 1 = +5V, pin 2 = GND.
- Output connector J2 (2-pin, 2.54 mm): pin 1 = VOUT (divider midpoint), pin 2 = GND.
- J1 GND and J2 GND are one `GND` net (R5). The GND net is also the R2 bottom-end net.
- Divider current at 5 V: 5 V / 20 kΩ = 0.25 mA, which is negligible for a passive reference.

## Value choices
- 10 kΩ per resistor (E12 values). Total 20 kΩ keeps the divider current at 0.25 mA. Standard 1 % tolerance (C17414 is a 1 % part), so the output is 2.5 V ± 1 % before any load effects. The brief allows standard tolerance.
- The output is unbuffered. A load on VOUT pulls the ratio down; the brief excludes buffering and load guarantees.

## Layout choices
- Board 29.0 mm × 14.0 mm (within the 30 × 25 mm limit).
- Two-layer board, all copper on F.Cu (top). Routing is by straight 0.3 mm traces (the brief's minimum trace width, so every trace meets R8). No vias, no zones.
- Trace routing: +5V J1 pin 1 -> R1 pin 1; R1 pin 2 (VOUT) trunk along y = 4 mm to J2 pin 1, with a short tap down to R2 pin 1; R2 pin 2 -> GND trunk at y = 11 mm, which connects J1 pin 2 and J2 pin 2.
- Clearance was left at KiCad's default 0.2 mm (the brief's minimum), and no parts or traces come closer than that according to DRC.
- Both resistors and both connectors are top-side. Connectors are vertical THT headers.
- Silkscreen labels "+5V", "GND" beside J1 and "VOUT", "GND" beside J2.

## LCSC part numbers (from web search snippets, not verified live)
- R1, R2 10k 0805 1 %: **C17414** (UNI-ROYAL 0805W8F1002T5E). The snippet showed a Basic tag. Stock and current Basic status were not checked live.
- J1, J2 2-pin 2.54 mm header: **C124375** (Ckmtw B-2100S02P-A110). Snippet showed stock; JLCPCB availability was not confirmed.
- RoHS compliance is claimed on the basis of the 0805 resistor and 2.54 mm header families; I did not check the RoHS declaration for C17414 or C124375.

## Known gaps / honesty notes
- CPL coordinates use a bottom-left origin, Y-up frame with rotation 0. Not verified against JLCPCB's placement preview; same caveat as board 00.
- Not done: no load test, no tolerance analysis beyond the 1 % part choice, no ESD or reverse-polarity protection (out of scope), no physical build.
