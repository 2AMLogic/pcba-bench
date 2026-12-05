# Simple LED indicator — run--aeaf4b2c

25 x 20 mm, two-layer, 1.6 mm FR4, 1 oz copper. All components on top.
J1 is a hand-soldered 2.54 mm 1x2 male header, pin 1 +5V, pin 2 GND.
D1 is KENTO KT-0603R, LCSC C2286, red 0603, 20 mA continuous rating,
catalog forward-voltage range 1.8–2.4 V. R1 is 330 ohms, 1%, 0.1 W,
C23138. At nominal Vf=2 V, I=(5-2)/330=9.09 mA; range at 5 V is
7.88–9.70 mA, below 20 mA. Resistor dissipation is at most 31.4 mW
including its -1% tolerance. No regulator or protection is required.

BOM includes the hand-soldered C124375 header; CPL includes only SMT parts.
Native KiCad coordinates/rotations are supplied. Confirm LED cathode polarity
against the fabrication drawing during the assembler's normal engineering review.
Public catalog: https://jlcpcb.com/partdetail/C2286,
https://jlcpcb.com/partdetail/C23138, https://jlcpcb.com/partdetail/C124375.
Live lookup found all three in stock and RoHS compliant during the run.

Validation reports are in evidence/. Electrical performance has not been measured.
No intentional functional omissions. Final check results are recorded separately in
STATUS.md; no clean-check claim is implied if a report contains a finding.

Final native evidence: ERC errors 0, DRC errors including opens 0, open connections 0. Toolkit errors 0. Pad-net assignment mismatches 0. See reports for locations.
