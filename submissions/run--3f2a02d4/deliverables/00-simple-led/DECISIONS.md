# 00-simple-led — design decisions

## Result
- KiCad 10.0.8 project: `board.kicad_pro`, `board.kicad_sch`, `board.kicad_pcb`. No custom symbols/footprints (`lib/` is empty; all parts from the KiCad system libraries).
- `kicad-cli sch erc`: 0 violations (`erc.json`).
- `kicad-cli pcb drc --schematic-parity --severity-all`: 0 violations, 0 unconnected items, 0 schematic-parity issues (`drc.json`).
- Fab: Gerbers (F/B Cu, Mask, Silk, Paste, Edge.Cuts), Excellon drill `board.drl`, in `fab/`.
- Assembly: `fab/bom.csv` (3 lines, every line has an LCSC part number), `fab/cpl.csv` (SMT parts only: R1, D1).

## Circuit
- `+5V` -> J1 pin 1; J1 pin 2 -> `GND`.
- `+5V` -> R1 (330 Ω) -> `LED_A` -> D1 anode; D1 cathode -> `GND`.
- LED current: I = (5 V − Vf) / R. Assumed Vf ≈ 2.0 V at ~10 mA (typical for a red 0805 LED; I did not open the LED datasheet to read the exact Vf). I = (5 − 2.0) / 330 ≈ 9.1 mA. Over a Vf range of 1.8–2.2 V this gives about 8.5–10.9 mA, so the target is met in the nominal case, and the 330 Ω standard value gives a "slightly below 10 mA" nominal result as the brief allows.
- The LED's continuous-current rating was not read from a datasheet. 9 mA is well below typical red 0805 ratings (20–25 mA), but this is an assumption, not a verified number.
- No regulator, protection, or control, per the brief's out-of-scope list.

## Board / layout choices
- Board outline 25.0 mm × 12.0 mm (within the 25 × 20 mm limit; the width is at the limit).
- Two-layer board, but all copper is on F.Cu (top only). Everything is routed with straight 0.3 mm traces; no vias, no zones. GND is one 0.3 mm trace.
- Both parts are on the top side (R10).
- Connector J1 is a 2-pin 2.54 mm vertical THT header (KiCad `PinHeader_1x02_P2.54mm_Vertical`). Pin 1 = +5V (square pad), pin 2 = GND; silkscreen labels "+5V" and "GND" sit beside the pins.
- LED D1 uses KiCad `LED_0805_2012Metric` at rotation 0 (pad 1 = cathode on the left, pad 2 = anode on the right).

## LCSC part numbers (from web search snippets, not verified against the live catalog)
- R1 330 Ω 1 % 0805: **C17630** (UNI-ROYAL 0805W8F3300T5E). Snippet marked it as JLCPCB Basic; stock was inconsistent in the snippets.
- D1 red LED 0805: **C84256** (NCD0805R1, Foshan NationStar). Snippet marked it as Basic and gave a 615–630 nm dominant wavelength. Its exact Vf and current ratings were not checked.
- J1 2-pin 2.54 mm header: **C124375** (Ckmtw B-2100S02P-A110). Snippet showed stock but I did not confirm JLCPCB availability for this number.
- I did not check assembly eligibility (Basic/Extended) or stock for any of these live. Check them in the JLCPCB parts library before ordering.

## Fabrication / assembly notes and known gaps
- CPL coordinates are written in a bottom-left origin, Y-up frame (origin at the outline's lower-left corner), with rotation as KiCad reports it (0° for both parts). I did not verify this against JLCPCB's preview; if the placement looks mirrored or shifted in JLCPCB's viewer, the CPL origin is the first thing to check.
- Gerbers and drill are exported with KiCad's default origin. The drill origin is absolute; the board is not aligned to any aux origin.
- The LED footprint is not rotated, so there is no rotation-convention risk there.
- The 0.3 mm trace width is a conservative choice, not a requirement from the brief (the brief gives no trace-width minimum for this board).
- Not done: no 3D render check, no mounting holes (out of scope), no reverse-polarity protection (out of scope), no physical build or test.
