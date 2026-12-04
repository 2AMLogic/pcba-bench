# 00-simple-led — Decisions

## Assumptions
- LED colour not specified: chose a red 0603 LED (KENTO KT-0603R, LCSC C2286, Vf ≈ 2.0 V, If max 20 mA).
- Board shape: 20 mm x 15 mm rectangle (limit 25 x 20), 2 copper layers, all parts on the top side.
- Power connector: 1x2 2.54 mm vertical pin header (LCSC C124375), hand-solderable through-hole. Pin 1 = +5V, pin 2 = GND.

## Design
- Series resistor R1 = 330 Ω (0603, UNI-ROYAL, LCSC C23138). I_LED = (5 V − 2.0 V) / 330 Ω = 9.1 mA, which is "slightly below 10 mA" with a standard E24 value and well under the LED's 20 mA continuous rating. Resistor power 27 mW (rated 100 mW).
- Topology: J1.1 (+5V) → R1 → D1 anode; D1 cathode → GND → J1.2. No regulator, no protection (out of scope).
- Layout: GND pours on both layers, 0.3 mm signal trace for the LED path. Silkscreen "+5V" and "GND" labels next to the header pins (R4).

## Verification (as run)
- `kct erc`: pass, 0 violations.
- `kct check --mfr jlcpcb`: 0 errors.
- `kicad-cli pcb drc --refill-zones`: 0 violations, 0 unconnected, 0 schematic parity issues.
- `kct validate --sync --lvs`: clean.
- Fab outputs in `fab/`: Gerbers (unzipped in `fab/gerbers/` and as `gerbers_jlcpcb.zip`), PTH/NPTH drill files, `bom.csv` (LCSC on every line), `cpl.csv`.

## Known gaps
- LCSC part availability was checked against the kct offline catalog only, not live stock.
- No mounting holes (out of scope).
