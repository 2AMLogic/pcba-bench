# Four-channel LVDS coupon
90 x 62 mm, four copper layers. Four TI SN65LVDS1DBVR single drivers and SN65LVDS2DBVR receivers. Driver pins 1=VCC, 2=GND, 3=Z-, 4=Y+, 5=LVTTL input. Receiver pins 1=VCC, 2=GND, 3=A+, 4=B-, 5=LVTTL output. Each input is pulled down with 10 kohm. Each receiver is terminated by 100 ohm 1% immediately before its inputs. R5–R8 terminate channels 1–4. One 100 nF bypass per IC; 10 uF at supply connector. External regulated 3.3 V only. No firmware.

J1: pin1=3.3 V, pin2=GND. J2/J3 odd pins 1,3,5,7 are channels 1–4; each following even pin is its ground. Headers are 2.54 mm, hand soldered.

## Stackup and impedance
Order JLCPCB 1.6 mm JLC04161H-7628 controlled-impedance stackup, outer copper 35 um, inner copper 15.2 um. L1 signals / 0.2104 mm 7628 FR4 / L2 GND / 1.065 mm core / L3 GND / 0.2104 mm 7628 / L4 slow supply and signal routing. Dk assumed 4.6. Dedicated continuous L2 GND has no signal tracks. Pair region has no through vias or mechanical holes. L3 also ground. No top copper pour loading the pair.

Coupled top-layer routes are 0.23 mm wide, 0.20 mm edge gap (0.43 mm centers). First-order microstrip estimate: Zse=87/sqrt(er+1.41)*ln(5.98h/(0.8w+t))=62.05 ohm; Zdiff=2 Zse*[1-0.48 exp(-0.96 s/h)]=100.18 ohm, within 100 ohm +/-15%. This empirical approximation excludes soldermask and trapezoidal etch; request 100 ohm differential controlled impedance and keep width/gap target with fab compensation. Fanout widens briefly at package pads and termination; controlled coupled section occupies most of the route. No measured TDR or eye qualification.

## Lengths and limitations
Each pair uses geometrically mirrored tracks with no pair vias. PCB-coordinate path lengths (including equal receiver fanouts and equal termination geometry) are reported per net in evidence/stats.json; intra-pair skew is nominally zero by construction (integer-coordinate rounding below 0.001 mm). Dedicated long corridors keep routing coupled; fanout is short and symmetric. No known electrical gaps; actual ERC/DRC and pin parity results are delivered. No measured bandwidth claim.

Sources: [TI pinout, LVTTL and LVDS specifications](https://www.ti.com/lit/ds/symlink/sn65lvds1.pdf), [driver catalog](https://jlcpcb.com/partdetail/TexasInstruments-SN65LVDS1DBVR/C465731), [receiver catalog](https://www.lcsc.com/product-detail/C38204.html), [JLC stackup](https://jlcpcb.com/impedance), [8-pin header](https://jlcpcb.com/partdetail/125656-B_2100S08PA110/C124381).

## Build and assembly conventions
KiCad 10; all SMT parts on top. BOM includes hand-soldered through-hole parts; CPL includes SMT only. Placement coordinates use the same absolute origin as Gerbers, with positive Y upward (PCB file Y downward). Rotation is KiCad top-side counterclockwise, pin 1 shown on fabrication and silkscreen artwork. Custom pin-block symbols are embedded and supplied in lib/. No firmware supplied.

Evidence: evidence/erc.json, drc.json, netlist.xml, stats.json and schematic.pdf are generated from delivered files. The independent pin-net comparison in stats.json compares the exported schematic netlist to every physical PCB pad. DRC uses schematic parity; no reported violations are intentionally suppressed. Public catalog availability is not a reservation of stock.

## Final automated checks
KiCad10.0.6: ERC 0 violations, DRC 0 violations, 0 unconnected items, 0 schematic-parity findings. Independent physical-pad/netlist comparison: 0 mismatches. 44 ordinary through vias; no blind/buried/microvias. Detailed JSON reports, schematic PDF and per-layer SVG plots are in `evidence/`. These checks establish file consistency and configured fabrication-rule compliance; they do not establish hardware performance or waive the limitations above.
