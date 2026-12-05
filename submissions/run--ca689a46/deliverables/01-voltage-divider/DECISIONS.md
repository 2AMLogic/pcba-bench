# Passive divider — run--ca689a46

30 x 25 mm, two layers, 1.6 mm FR-4, 1 oz copper. 0.30 mm minimum tracks and 0.20 mm clearance. All parts top side. Both 2.54 mm headers are hand soldered after SMT and excluded from CPL.

J1: pin 1 = 5 V input; pin 2 = ground. J2: pin 1 = VOUT; pin 2 = same ground. R1 and R2 are identical 10 kohm 1% 0603 fixed resistors. Vout/Vin = R2/(R1+R2) = 0.500 nominal. At 5 V input, current is 250 uA and each resistor dissipates 0.625 mW. Independent 1% tolerances produce ratios from 0.495 to 0.505. Output Thevenin resistance is 5 kohm: ratio is specified unloaded, as permitted by the brief. A 10 Mohm meter introduces approximately 0.05% loading error.

Sources: [10k resistor](https://www.lcsc.com/product-detail/C25804.html), [2.54 mm header](https://www.lcsc.com/product-detail/C124375.html). Parts are cataloged as RoHS. Live stock and assembler sourcing are order-time checks.

Gerbers and drills are in fab/. Edge.Cuts is the closed outline. CPL uses lower-left origin, positive Y upwards in mm and top-side rotations. Header pin 1 has a square pad; pin functions are labelled.

See evidence/erc.rpt and evidence/drc.rpt for actual check results, including schematic parity; evidence/netlist.xml is the independent KiCad schematic export. No hardware measurements have been made. No functional omissions intended.
