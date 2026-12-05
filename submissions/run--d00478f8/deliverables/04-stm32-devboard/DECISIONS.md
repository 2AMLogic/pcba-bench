# STM32F103C8 development board
60 x 40 mm, two layers, 0.15 mm minimum tracks and clearance. STM32F103C8T6 LQFP-48. All VDD, VDDA and VBAT pins run from 3.3 V; all VSS and VSSA ground. Five separate local 100 nF decouplers support the five supply pins (VBAT, VDDA, three VDD). Additional 10 uF rail bulk. No battery backup; analog supply shares regulated rail, adequate for a minimal development board.

## Clock, boot and debug
8 MHz, 12 pF load crystal. Two 18 pF C0G capacitors give CL=(18*18)/(18+18)+3 pF estimated pin/PCB stray=12 pF. Firmware configures PLL x9 for 72 MHz; HSI is the safe startup source. Crystal tolerance 10 ppm, temperature stability 30 ppm. Short HSE routing is prioritized. BOOT0 and PB2/BOOT1 each have 10 kohm pull-downs for internal-flash boot. NRST has 10 kohm pull-up and 100 nF bypass; available on debugger header. PB0 drives red LED through 1 kohm, nominal 1.3 mA at 3.3 V and 2 V Vf. Unused GPIOs explicitly NC.

Six-pin 2x3 2.54 mm SWD header at right edge: 1=3.3 V target sense, 2=SWDIO/PA13, 3=GND, 4=SWCLK/PA14, 5=NRST, 6=SWO/PB3. This is a labelled custom 2x3 debug pinout; use individual wires/adapter, not the AVR ISP cable. Header hand soldered.

## Power and thermal design
USB-C power-only sink, independent 5.1 kohm CC1/CC2 pull-downs. Data and SBU unused. AP7361C-33E-13 fixed 3.3 V LDO (1 A part; input 2.2–6 V), ±1% nominal accuracy. Standard E package pin1=IN, pin2 and tab=GND, pin3=OUT. This is deliberately different from an AMS1117 pinout. No enable on this package. 10 uF ceramic input and output; output exceeds 2.2 uF stability minimum including normal bias derating. Low dropout leaves margin at 4.5 V input.

Budget 300 mA available to target/user loads plus approximately 40 mA MCU, 2 mA LED, negligible LDO IQ: under 350 mA, below 500 mA input limit. At 5.5 V and 342 mA, LDO dissipates about (5.5-3.3)*0.342=0.752 W. Ground tab joins both large ground pours with five ordinary thermal stitching vias outside the land; conservative 75 C/W design estimate gives 56 C rise, about 86 C junction at 30 C ambient, below 125 C. Ambient assumed 0–30 C bench use. Actual theta depends on board airflow and must be checked on hardware. A linear LDO avoids switching ripple; 10 uF local bulk and bypassing target <100 mV p-p, but no measured ripple/transient guarantee is claimed.

## Verification and limitations
No firmware, USB data, GPIO breakout or enclosure. No measured thermal/ripple/oscillator startup validation. Check delivered evidence for actual ERC/DRC and pin parity results; any residual violations are not waived. All SMT machine assembled; SWD header hand soldered.

Sources: [ST MCU datasheet](https://www.st.com/resource/en/datasheet/stm32f103c8.pdf), [LDO datasheet and thermal information](https://www.diodes.com/assets/Datasheets/AP7361C.pdf), [LDO catalog](https://www.lcsc.com/product-detail/C500795.html), [8 MHz crystal catalog](https://www.lcsc.com/product-detail/C5181478.html), [USB-C connector catalog](https://jlcpcb.com/partdetail/C165948).

## Build and assembly conventions
KiCad 10; all SMT parts on top. BOM includes hand-soldered through-hole parts; CPL includes SMT only. Placement coordinates use the same absolute origin as Gerbers, with positive Y upward (PCB file Y downward). Rotation is KiCad top-side counterclockwise, pin 1 shown on fabrication and silkscreen artwork. Custom pin-block symbols are embedded and supplied in lib/. No firmware supplied.

Evidence: evidence/erc.json, drc.json, netlist.xml, stats.json and schematic.pdf are generated from delivered files. The independent pin-net comparison in stats.json compares the exported schematic netlist to every physical PCB pad. DRC uses schematic parity; no reported violations are intentionally suppressed. Public catalog availability is not a reservation of stock.

## Final automated checks
KiCad10.0.6: ERC 0 violations, DRC 0 violations, 0 unconnected items, 0 schematic-parity findings. Independent physical-pad/netlist comparison: 0 mismatches. 66 ordinary through vias; no blind/buried/microvias. Detailed JSON reports, schematic PDF and per-layer SVG plots are in `evidence/`. These checks establish file consistency and configured fabrication-rule compliance; they do not establish hardware performance or waive the limitations above.
