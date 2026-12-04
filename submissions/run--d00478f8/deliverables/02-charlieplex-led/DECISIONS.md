# Nine-LED charlieplex display
45 x 49 mm, two layers. MCU ATtiny85-20SU, 208 mil SOIC-8, internal RC clock. Use default 1 MHz clock (8 MHz oscillator divided by CKDIV8) at 3.3–5 V; no external clock required. Reset remains reset with a 10 kohm pull-up; PB4 is unused. A=PB0, B=PB1, C=PB2, D=PB3; each passes through its own equal 390 ohm 1% resistor before the matrix. LED cathode is pad 1, anode pad 2.

Ordered pairs (anode,cathode), D1–D9: (A,B), (B,A), (A,C), (C,A), (A,D), (D,A), (B,C), (C,B), (B,D). All nine distinct. Physical display is a 3x3 grid. Firmware must drive one selected pair, leave other two lines high impedance, and blank while switching. Peak nominal (5-2)/(2*390)=3.85 mA; conservative Vf=1.8 V and -1% resistor gives 4.14 mA. GPIO drops reduce this. At 3.3 V nominal current about 1.67 mA. Use single-LED scanning; worst current MCU plus LED comfortably below 100 mA (budget 15 mA).

ISP pinout J2: 1 MISO/PB1, 2 VCC, 3 SCK/PB2, 4 MOSI/PB0, 5 RESET/PB5, 6 GND. Programmer connects directly to MCU side of resistors. Matrix load limited to a few mA and unselected pins float under reset. Use programmer SCK <=125 kHz with default 1 MHz target clock. Do not program RSTDISBL or external-clock fuses. External supply and programmer voltage must agree; only one source should supply VCC. Headers hand soldered. C1 100 nF at MCU VCC; C2 bulk 1 uF.

No firmware or measured validation. Routing/clearance and pin parity are checked in evidence. Catalog sourcing is identified per BOM; no reservation of stock.

Sources: [Microchip datasheet, pin configuration and serial programming](https://ww1.microchip.com/downloads/en/DeviceDoc/atmel-2586-avr-8-bit-microcontroller-attiny25-attiny45-attiny85_datasheet.pdf), [MCU catalog](https://www.lcsc.com/product-detail/C31540447.html), [LED catalog, 20 mA and 1.8–2.4 V](https://www.lcsc.com/product-detail/C2286.html), [390 ohm resistor](https://www.lcsc.com/product-detail/C23151.html).

## Build and assembly conventions
KiCad 10; all SMT parts on top. BOM includes hand-soldered through-hole parts; CPL includes SMT only. Placement coordinates use the same absolute origin as Gerbers, with positive Y upward (PCB file Y downward). Rotation is KiCad top-side counterclockwise, pin 1 shown on fabrication and silkscreen artwork. Custom pin-block symbols are embedded and supplied in lib/. No firmware supplied.

Evidence: evidence/erc.json, drc.json, netlist.xml, stats.json and schematic.pdf are generated from delivered files. The independent pin-net comparison in stats.json compares the exported schematic netlist to every physical PCB pad. DRC uses schematic parity; no reported violations are intentionally suppressed. Public catalog availability is not a reservation of stock.

## Final automated checks
KiCad10.0.6: ERC 0 violations, DRC 0 violations, 0 unconnected items, 0 schematic-parity findings. Independent physical-pad/netlist comparison: 0 mismatches. 28 ordinary through vias; no blind/buried/microvias. Detailed JSON reports, schematic PDF and per-layer SVG plots are in `evidence/`. These checks establish file consistency and configured fabrication-rule compliance; they do not establish hardware performance or waive the limitations above.
