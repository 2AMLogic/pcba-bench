# Four-channel LVDS coupon — run--aeaf4b2c

70 x 70 mm, four-layer, JLCPCB JLC04161H-3313, nominal 1.6 mm.
Construction: F.Cu 35 um; 0.0994 mm FR4-3313 prepreg Er=4.1;
In1.Cu 15.2 um; 1.265 mm core Er=4.6; In2.Cu 15.2 um;
0.0994 mm prepreg Er=4.1; B.Cu 35 um. Order this construction explicitly,
with ENIG and controlled differential impedance, rather than substituting 7628.
Solder masks are modelled as 10 um; loss tangent 0.02 is an assumed value.
Stackup source: https://jlcpcb.com/impedance (also embodied in kct's named preset).

Four independent SN65LVDS1DR transmitters and SN65LVDS2DR receivers operate
from the single external 3.3 V rail. Driver pins 7 Y / 8 Z connect to receiver
pins 2 A / 1 B respectively. The receiver's TTL output is pin 7. Each driver
input has a 10 kohm pull-down, so an undriven input represents logic low.
No enable pins or firmware are needed. Every IC has local 100 nF bypass;
10 uF bulk is at J1. Check polarity against TI's function tables at bring-up.
Datasheet: https://www.ti.com/lit/ds/symlink/sn65lvds1.pdf.

Each pair is 0.15 mm wide with 0.20 mm edge-to-edge gap through its main run.
kct's edge-coupled microstrip calculation against JLC04161H-3313 gives
Zdiff=98.82 ohms (odd-mode 49.41 ohms, even-mode 58.72 ohms), within 100 +/-15%.
The pair fans converge/diverge symmetrically at the ICs; the short escapes are
less coupled and are not claimed to have constant impedance through package pads.
100 ohm 1% terminations sit at the receiver ends, across P/N, with symmetric
short branches. F.Cu pair routing uses no vias. In1 is the adjacent ground plane;
there are no signal traces on either internal plane. Only ordinary plated through
vias are used for other nets. Plane-clearance holes for connector/other-signal
vias are outside the central coupled-pair corridors.

Saved copper length totals (including the termination branches):
CH1 P=36.081077 mm, N=36.081076 mm; skew=0.000001 mm.
CH2, CH3, CH4: P=N=36.081076 mm; computed skew=0.
These are board-file geometric sums, not measured propagation delays. Pair vias=0.
See lengths.json. Equal terminal-pad geometry and symmetric terminations preserve
matching between the corresponding driver/receiver pads.

J1: 1 +3V3, 2 GND. J2: 1 IN1, 2 GND, 3 IN2, 4 GND, 5 IN3, 6 GND,
7 IN4, 8 GND. J3 has the same alternation for OUT1..OUT4. All headers are
2.54 mm and are hand soldered. CPL includes every SMT part. Logic headers are
for high-impedance instrumentation, not driving 50 ohm oscilloscope loads.
Live catalog found receiver stock sufficient for five boards (four receivers per
board); recheck inventory when ordering. No measured bandwidth/eye testing.

Native ERC/DRC and toolkit reports are in evidence/. Final known findings,
including assembly spacing/mask advisories, are listed in STATUS.md. A clean
native check is not a claim that every toolkit manufacturing gate passes.

Final native evidence: ERC errors 0, DRC errors including opens 0, open connections 0. Toolkit errors 6. Pad-net assignment mismatches 0. See reports for locations.
