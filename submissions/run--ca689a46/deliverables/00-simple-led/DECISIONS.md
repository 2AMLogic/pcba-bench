# Simple LED indicator — run--ca689a46

25 x 20 mm, two layers, 1.6 mm FR-4, 1 oz copper. All components on top. 0.30 mm tracks and 0.20 mm copper clearance. No special fab process required.

J1 pin 1 = +5 V; pin 2 = ground. Hand-solder J1 after SMT assembly. R1 is 330 ohm 1%, 0.1 W. D1 is KENTO KT-0603R, red, 0603; pad 1 is cathode. At nominal Vf = 2 V, I = (5-2)/330 = 9.09 mA. Across catalog Vf 1.8–2.4 V, current is 7.88–9.70 mA, below the 20 mA LED rating. Resistor dissipation at Vf=1.8 V is 31 mW, below 100 mW.

Sources: [LED catalog](https://www.lcsc.com/product-detail/C2286.html), [330 ohm resistor](https://www.lcsc.com/product-detail/C23138.html), [2.54 mm header](https://www.lcsc.com/product-detail/C124375.html). Catalog entries identify the parts; stock and assembly feeder availability remain order-time checks. No substitute part is authorized by this design.

Fabrication: upload copper, mask, silkscreen, Edge.Cuts Gerbers and plated drill file in fab/. Edge.Cuts is the closed rectangular outline. CPL origin is lower-left of the PCB, positive Y upwards, top side; units mm. J1 is in BOM but intentionally absent from CPL because it is hand soldered. LED polarity is identified by footprint cathode mark and K silk. The assembly preview must respect pad 1 = cathode.

Validation results are recorded verbatim in evidence/erc.rpt and evidence/drc.rpt; netlist.xml is exported from the schematic, and DRC includes schematic parity. The hardware is unbuilt and no measured performance is claimed. No functional omissions intended.
