# 01-voltage-divider — Decisions

## Assumptions
- No load specified: chose R1 = R2 = 10 kΩ (1 %, 0603, UNI-ROYAL 0603WAF1002T5E, LCSC C25804, a JLCPCB basic part). Total 20 kΩ draws 0.25 mA from 5 V; output impedance 5 kΩ, suitable for a high-impedance meter. Ratio R2/(R1+R2) = 0.5 exactly by value; ±1 % parts give ±1 % worst-case ratio error.
- Connectors: two separate 1×2 2.54 mm through-hole pin headers (LCSC C124375, Ckmtw B-2100S02P-A110), J1 = input (pin 1 = 5 V, pin 2 = GND), J2 = output (pin 1 = 2.5 V, pin 2 = GND), placed at opposite board edges, both silkscreened.
- Board outline 25 mm × 15 mm (limit 30 × 25 mm). No mounting holes.

## Design
- VIN → R1 → VOUT → R2 → GND. Input and output grounds are one GND net (R5).
- Only passive fixed parts: two resistors, two headers (R2).
- 2-layer, routed entirely on F.Cu with 0.4 mm tracks and 0.2 mm clearance (project min track 0.3 mm / min clearance 0.2 mm per R8).
- All parts RoHS (JLCPCB-stocked SMD/TH parts are RoHS).

## Verification
- ERC 0 errors; DRC with schematic parity 0 errors / 0 unconnected / 0 parity issues (`drc.rpt`).
- `fab/`: Gerbers, Excellon drill + maps, `bom.csv` (LCSC on every line), `cpl.csv`.

## Known gaps
- Schematic uses net labels on pin stubs instead of drawn wires.
- LCSC codes C25804 (10k) and C124375 (1x2 header) were verified against LCSC product pages during the run.
