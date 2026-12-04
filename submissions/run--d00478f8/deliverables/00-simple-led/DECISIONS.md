# Simple LED indicator
A 22 x 16 mm, two-layer board. 5 V input on J1 pin 1; ground pin 2. Red KENTO KT-0603R LED, 0603, cathode pad 1. R1 is 330 ohm 1%, 0.1 W. Nominal current (5-2)/330 = 9.09 mA; catalog Vf 1.8–2.4 V gives 7.88–9.70 mA at 5 V (9.80 mA including -1% resistor). LED continuous rating 20 mA; maximum resistor dissipation about 32 mW. No regulator; no reverse polarity protection, as allowed.

The 2.54 mm power header is hand soldered. All copper is routed on top, 0.3 mm minimum width, 0.2 mm clearance. No electrical or routing gaps are known; see generated ERC/DRC for actual results. Bench operation has not been measured.

Sources: [LED catalog](https://www.lcsc.com/product-detail/C2286.html), [330 ohm resistor](https://www.lcsc.com/product-detail/C23138.html), [header, RoHS and 3 A rating](https://jlcpcb.com/partdetail/B-2100S02P-A110/C124375).

## Build and assembly conventions
KiCad 10; all SMT parts on top. BOM includes hand-soldered through-hole parts; CPL includes SMT only. Placement coordinates use the same absolute origin as Gerbers, with positive Y upward (PCB file Y downward). Rotation is KiCad top-side counterclockwise, pin 1 shown on fabrication and silkscreen artwork. Custom pin-block symbols are embedded and supplied in lib/. No firmware supplied.

Evidence: evidence/erc.json, drc.json, netlist.xml, stats.json and schematic.pdf are generated from delivered files. The independent pin-net comparison in stats.json compares the exported schematic netlist to every physical PCB pad. DRC uses schematic parity; no reported violations are intentionally suppressed. Public catalog availability is not a reservation of stock.

## Final automated checks
KiCad10.0.6: ERC 0 violations, DRC 0 violations, 0 unconnected items, 0 schematic-parity findings. Independent physical-pad/netlist comparison: 0 mismatches. 0 ordinary through vias; no blind/buried/microvias. Detailed JSON reports, schematic PDF and per-layer SVG plots are in `evidence/`. These checks establish file consistency and configured fabrication-rule compliance; they do not establish hardware performance or waive the limitations above.
