# Charlieplex LED display — run--ca689a46

50 x 55 mm, two copper layers, 1.6 mm FR-4, 1 oz copper. Tracks >=0.20 mm; copper clearance >=0.20 mm. All components top. 3x3 red LED grid, with D1–D3 top row, D4–D6 middle, D7–D9 bottom. Pin 1 of each LED is cathode, identified by library polarity mark.

ATtiny85-20SU, SOIC-8 208 mil body. PB0, PB1, PB2 and PB3 drive lines A, B, C and D respectively through four matched 390 ohm 1% series resistors. Nine ordered (anode,cathode) pairs: D1 AB, D2 BA, D3 AC, D4 CA, D5 AD, D6 DA, D7 BC, D8 CB, D9 BD. Each is unique. Firmware must illuminate one LED at a time, driving one GPIO high, one low and leaving the other two high impedance. Firmware is outside scope.

Two resistors are in every selected LED path: I at 5 V, Vf=2 V is 3/780=3.85 mA; with Vf=1.8 V and both resistors -1%, I<=3.2/772.2=4.14 mA. GPIO voltage drops only reduce this. At 3.3 V current is approximately 1.67 mA. LED rating is 20 mA. AVR plus one active LED is budgeted below 15 mA, comfortably below 100 mA.

Use factory internal RC clock (8 MHz with CKDIV8 initially giving 1 MHz); preserve RESET and SPIEN fuses. PB5 is reset, with external 10k pull-up. PB4 is unused and explicitly NC. C1 is local 100 nF bypass and C2 1 uF bulk. ISP header standard: 1 MISO/PB1, 2 VCC, 3 SCK/PB2, 4 MOSI/PB0, 5 RESET, 6 GND. Programmer connects before matrix resistors, limiting incidental LED loads to under 4.2 mA. Use a programmer capable of sourcing/sinking this current and ISP clock <=250 kHz at factory 1 MHz CPU clock. Do not power from both programmer and external supply simultaneously.

J1 and J2 are hand-soldered through-hole headers and omitted from CPL. CPL coordinates use board lower-left as origin, positive Y upwards, mm. All SMT parts are included. Consult the exact ERC and DRC reports in evidence/, including schematic parity; no check failure is waived by this note.

Sources: [ATtiny datasheet](https://ww1.microchip.com/downloads/en/DeviceDoc/atmel-2586-avr-8-bit-microcontroller-attiny25-attiny45-attiny85_datasheet.pdf), [MCU catalog](https://www.lcsc.com/product-detail/C89852.html), [LED](https://www.lcsc.com/product-detail/C2286.html), [390 ohm resistor](https://www.lcsc.com/product-detail/C23151.html). Catalog stock and machine-assembly availability require confirmation at order time. No measured hardware behavior claimed.

Routing failures from generator: []
