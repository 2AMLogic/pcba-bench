# 01-voltage-divider — design decisions

## Circuit
J1 (input): pin 1 = VIN (5 V), pin 2 = GND. R1 runs from VIN to VOUT and R2 from VOUT to GND. Both are 10 kΩ ±1 % 0603 thick film (UNI-ROYAL 0603WAF1002T5E, C25804). J2 (output): pin 1 = VOUT, pin 2 = GND. Input and output share GND.
- Ratio = R2/(R1+R2) = 0.5, so VOUT is 2.5 V at 5 V in. Worst case with ±1 % parts is 0.495 to 0.505.
- Input current is 5 V / 20 kΩ = 0.25 mA (1.25 mW). This is negligible, and the output impedance is 5 kΩ.
- I assumed a high-impedance load (≥ 1 MΩ gives < 0.5 % error). The output is unbuffered, as the brief puts buffering out of scope.

## Board
- 28 × 20 mm (limit is 30 × 25), 2 layers, parts on the top side only. J1/J2 are THT 1×2 2.54 mm male headers (C124375).
- All signal tracks are 0.3 mm with clearance ≥ 0.2 mm. The project DRC rules are set to a 0.3 mm minimum track and 0.2 mm clearance. There is a GND pour on B.Cu.
- The silkscreen labels VIN/GND and OUT/GND and marks pin 1.

## Verification
- kicad-cli DRC (with schematic parity): 0 errors, 0 unconnected items, 0 parity issues.
- ERC: 0 errors.
- I checked the LCSC part numbers against the JLCPCB parts API during the run, and both were in stock.

## Known gaps
- `cpl.csv` Y coordinates are negative (KiCad Y-up export), and I did not correct rotations for JLC offsets. The resistors are not polarised, so this should not matter here.
- I generated the schematic with net labels instead of wires (`scripts/b01.py`).
