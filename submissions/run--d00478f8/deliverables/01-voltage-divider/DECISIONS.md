# Passive voltage divider
28 x 18 mm, two copper layers, all routing on front. Fixed equal 10 kohm, 1%, 0603 resistors: Vout/Vin = R2/(R1+R2) = 0.5 nominal. At 5 V, divider current 250 uA, each resistor dissipates 0.625 mW. Independent worst-case 1% resistor tolerances give ratio 0.495–0.505. Output source resistance 5 kohm. Ratio assumes a high-impedance load: 10 Mohm meter causes about 0.05% loading error. Buffering and loaded ratio guarantees are outside scope.

J1 pin 1 input, pin 2 ground; J2 pin 1 divided output, pin 2 common ground. Both headers 2.54 mm and hand soldered. Only fixed resistors and connectors assembled. Minimum trace width 0.3 mm and clearance 0.2 mm. No electrical or routing gaps are known; verification results are in evidence/. No measured validation.

Sources: [10 kohm 1% resistor catalog](https://www.lcsc.com/product-detail/C25804.html), [RoHS header catalog](https://jlcpcb.com/partdetail/B-2100S02P-A110/C124375).

## Build and assembly conventions
KiCad 10; all SMT parts on top. BOM includes hand-soldered through-hole parts; CPL includes SMT only. Placement coordinates use the same absolute origin as Gerbers, with positive Y upward (PCB file Y downward). Rotation is KiCad top-side counterclockwise, pin 1 shown on fabrication and silkscreen artwork. Custom pin-block symbols are embedded and supplied in lib/. No firmware supplied.

Evidence: evidence/erc.json, drc.json, netlist.xml, stats.json and schematic.pdf are generated from delivered files. The independent pin-net comparison in stats.json compares the exported schematic netlist to every physical PCB pad. DRC uses schematic parity; no reported violations are intentionally suppressed. Public catalog availability is not a reservation of stock.

## Final automated checks
KiCad10.0.6: ERC 0 violations, DRC 0 violations, 0 unconnected items, 0 schematic-parity findings. Independent physical-pad/netlist comparison: 0 mismatches. 0 ordinary through vias; no blind/buried/microvias. Detailed JSON reports, schematic PDF and per-layer SVG plots are in `evidence/`. These checks establish file consistency and configured fabrication-rule compliance; they do not establish hardware performance or waive the limitations above.
