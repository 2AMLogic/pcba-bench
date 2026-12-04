# Voltage divider — run--aeaf4b2c

30 x 25 mm, two-layer, 1.6 mm FR4, 1 oz copper. Top-side parts.
J1 pin 1 VIN, J1 pin 2 GND; J2 pin 1 VOUT, J2 pin 2 GND.
Both connectors are 2.54 mm 1x2 C124375 headers, hand soldered.
R1 and R2 are identical fixed 10 kohm, 1%, 0.1 W, 0603 resistors (C25804).
VOUT/VIN=R2/(R1+R2)=0.5 nominal, giving 2.5 V from 5 V unloaded.
Quiescent current is 250 uA, resistor dissipation 0.625 mW each.
Independent worst-case 1% tolerances give ratio 0.495–0.505.
The output has 5 kohm Thevenin impedance; loading changes the ratio,
as expressly allowed by the brief. No active, adjustable or protection parts.

0.3 mm tracks and 0.2 mm project clearance floor. Ordinary plated holes.
BOM includes hand-fit headers; CPL covers only R1 and R2.
Public catalog: https://jlcpcb.com/partdetail/C25804 and
https://jlcpcb.com/partdetail/C124375. Live lookup found stocked RoHS parts.

Validation reports are in evidence/. No intentional functional omissions.
Performance is calculated, not measured. Final check results are recorded in
STATUS.md; consult the reports for any outstanding findings.

Final native evidence: ERC errors 0, DRC errors including opens 0, open connections 0. Toolkit errors 0. Pad-net assignment mismatches 0. See reports for locations.
