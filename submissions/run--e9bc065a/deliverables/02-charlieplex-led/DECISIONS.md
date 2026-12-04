# 02-charlieplex-led — design decisions

## MCU
- U1 is an ATtiny85-20SU in SOIC-8 208 mil (LCSC C31540447, about 900 in stock when I checked; the other ATtiny85-20SU listing C89852 showed 0 stock). It runs from its internal 8 MHz RC oscillator, and there is no crystal.
- Decoupling: C1 is 100 nF X7R 0603 next to the VCC pin (8), and C2 is 10 µF 0805 bulk at the power input.
- RESET (pin 1, PB5) has a 10 kΩ pull-up (R5) to VCC and goes to ISP pin 5. It stays as reset, so the RSTDISBL fuse must not be programmed (firmware/fuse note).
- PB4 (pin 3) is unused. It is left unconnected in the schematic and is marked no-connect. Firmware should enable its internal pull-up.

## Charlieplexing
- There are four lines. The MCU pins are PB0 (MOSI), PB1 (MISO), PB2 (SCK) and PB3. Each one goes through its own 330 Ω series resistor (R1–R4, all the same value, so current limiting is matched) to the matrix nets LINE0–LINE3.
- LEDs are listed as anode line → cathode line, and each one has a distinct ordered pair:
  D1 L0→L1, D2 L1→L0, D3 L0→L2, D4 L2→L0, D5 L0→L3, D6 L3→L0, D7 L1→L2, D8 L2→L1, D9 L1→L3.
- An LED's current path always passes through two 330 Ω resistors. The peak current is (5.0 V − 2.0 V) / 660 Ω = **4.55 mA** at 5 V, at or below the ~4.6 mA limit. Pin output resistance makes the real figure lower, and at 3.3 V it is about 2 mA.
- The LEDs are red 0805 parts (NCD0805R1, C84256, Vf ≈ 2.0 V, 20 mA rated), placed in a physical 3 × 3 grid at 7 × 5.5 mm pitch with D1..D9 in row-major order.

## ISP sharing
- The ISP header J2 (2×3, 2.54 mm, C65114) has the standard pinout: 1 MISO=PB1, 2 VCC, 3 SCK=PB2, 4 MOSI=PB0, 5 RESET, 6 GND.
- The ISP lines connect directly to the MCU pins. The 330 Ω resistors sit between the MCU pins and the LED matrix.
- During programming, the most any ISP line has to supply into the matrix is about 2 × (5 − 2) / 660 Ω ≈ 9 mA. The LEDs need two series resistors plus about 2 V Vf before they conduct, so the logic levels on MOSI/SCK/MISO are not pulled out of spec.
- **Caveat:** with ISP logic levels the LEDs may glow faintly during programming. A very weak programmer (one with > 1 kΩ series resistance) could see degraded edges. Usual USBasp/AVRISP programmers drive this easily. I have not tested this on hardware.

## Power
- Power comes in on J1 (1×2 2.54 mm header, C124375): pin 1 VCC (3.3–5 V), pin 2 GND.
- Worst-case current is one LED at 4.6 mA plus the MCU at about 8 mA, which is well under 100 mA.

## Board
- 36 × 44 mm (limit 50 × 55), 2 layers, all parts on the top side.
- Tracks are 0.25 mm and clearance is 0.2 mm (the project DRC minimum is 0.2/0.2). There is a GND pour on B.Cu, and vias are 0.6/0.3 mm.
- I routed the board with my own grid router (`scripts/b02.py`, `tools/gen.py`).
- kicad-cli DRC with schematic parity: 0 errors, 0 unconnected items, 0 parity issues. ERC: 0 errors.

## Known gaps
- I did not adjust `cpl.csv` rotations for JLCPCB's per-package rotation offsets, and Y values are KiCad Y-up (negative). Check LED and U1 orientation in JLC's preview.
- The schematic uses net labels on every pin and no drawn wires. It is functional, but less readable than a hand-drawn schematic.
- There is no firmware (out of scope).
