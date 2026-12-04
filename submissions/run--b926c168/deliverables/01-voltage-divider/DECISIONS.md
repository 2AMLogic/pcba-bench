# 01-voltage-divider — Decisions

## Assumptions
- No load specified: chose R1 = R2 = 10 kΩ (0603, 1 %, UNI-ROYAL 0603WAF1002T5E, LCSC C25804). Divider current from 5 V is 250 µA; output impedance 5 kΩ (unbuffered, per brief).
- Output ratio 0.5 is set by two equal fixed resistors; 1 % parts give ±1 % worst-case ratio error.
- Connectors: two separate 1x2 2.54 mm vertical pin headers (LCSC C124375), J1 = input (pin 1 = 5V, pin 2 = GND), J2 = output (pin 1 = OUT, pin 2 = GND). Common ground.
- Board: 22 mm x 14 mm, 2 layers, all parts on top.

## Design
- VOUT = 5 V · R2/(R1+R2) = 2.5 V.
- Routing: 0.3 mm traces, 0.2 mm clearance set on the router; zone clearance 0.25 mm, minimum pour width 0.3 mm (meets R8). GND pours on both layers.
- Silkscreen labels "5V", "GND", "OUT", "GND" beside the header pins.

## Verification (as run)
- `kct erc`: pass. `kct check --mfr jlcpcb`: 0 errors.
- `kicad-cli pcb drc --refill-zones`: 0 errors, 0 unconnected, 0 parity issues.
- `kct validate --sync --lvs`: clean.
- Fab outputs in `fab/`: Gerbers (`fab/gerbers/`, `gerbers_jlcpcb.zip`), drill files, `bom.csv` with LCSC numbers, `cpl.csv`.

## Known gaps
- RoHS: all chosen parts are listed as RoHS in the LCSC catalog, but this was checked against kct's offline catalog only.
