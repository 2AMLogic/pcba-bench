# 02-charlieplex-led — Decisions

## Assumptions / choices
- MCU: ATtiny85-20SU (SOIC-8 wide body, LCSC C89852), internal RC clock (no crystal; PB3/PB4 remain free of XTAL duty). SMD so it is machine-assembled.
- LEDs: nine red 0805 (Nationstar NCD0805R1, C84256), Vf ≈ 2.0 V, placed as a 3 × 3 grid on an 8 mm × 10 mm pitch (columns x = 12/20/28 mm, rows y = 16/26/36 mm).
- Matrix lines: L0..L3 driven from PB0, PB1, PB2, PB3 (pins 5, 6, 7, 2). PB4 unused (no-connect). RESET (PB5) is kept as reset.
- Board 44 mm × 53 mm (limit 50 × 55), 2 layers. Tracks 0.2 mm, clearance 0.2 mm, vias 0.6/0.3 mm.

## Charlieplex map (anode line, cathode line) — all nine pairs distinct
D1 (L0,L1), D2 (L1,L0), D3 (L0,L2), D4 (L2,L0), D5 (L1,L2), D6 (L2,L1), D7 (L0,L3), D8 (L3,L0), D9 (L1,L3). Three pairs of the twelve possible are unused.

## Current limiting (R3)
One 330 Ω resistor in series with each of the four lines (R1–R4), so every LED path always has exactly two resistors (660 Ω) regardless of which pair is lit: matched across lines.
Peak current at 5 V, ignoring GPIO output drop: (5 − 2.0) / 660 = 4.5 mA ≤ 4.6 mA. With realistic AVR output drop (≈0.3–0.5 V at this current) it is ≈ 3.8–4.1 mA. At 3.3 V: (3.3 − 2.0)/660 ≈ 2 mA.

## Power budget (R8)
MCU active at 8 MHz, 5 V: ≈ 5 mA. Only one LED is on at any instant in a charlieplex scan: ≤ 4.5 mA. Total < 10 mA ≪ 100 mA. 100 nF X7R decoupling (C1, C14663) is placed 6 mm from the VCC pin with a short direct VCC track and a via to the ground return.

## Reset (R5) and ISP (R6, R7)
- RESET pulled up to VCC with 10 kΩ (R5); also brought to ISP pin 5. Not fused as GPIO.
- ISP J2 (2×3, 2.54 mm): 1 MISO = PB1, 2 VCC, 3 SCK = PB2, 4 MOSI = PB0, 5 RESET, 6 GND. Pin 1 is marked "1" on the silkscreen.
- MOSI/MISO/SCK share PB0/PB1/PB2 with matrix lines L0/L1/L2. The LEDs sit *behind* the 330 Ω line resistors; the worst-case load an LED path puts on a programming line is one LED + 660 Ω ≈ 4.5 mA, far below what the programmer or the ATtiny output can drive, and the LED paths cannot pull a line past a logic threshold while it is actively driven. The ISP connects directly at the MCU pins, so the resistors isolate the programmer from the matrix. Programming is therefore reliable; some LEDs may flicker during programming, which is harmless.

## Layout notes
- Four horizontal line buses on B.Cu between every LED row; LED pads reach them with short F.Cu stubs and vias. Line trunks and series resistors run down the left edge on F.Cu. MCU, pull-up and decoupling sit in the top band; ISP header is at the bottom edge, power header at the top right with "VCC"/"GND" silkscreen.
- The LED footprint pad 1 (cathode) is at the lower pad of each LED (silk bar marks the cathode).

## Verification
- ERC: 0 errors. DRC with schematic parity and JLCPCB-compatible rules: 0 violations, 0 unconnected, 0 parity issues (`drc.rpt`).
- `fab/`: Gerbers, Excellon drill + maps, `bom.csv` (LCSC on every line), `cpl.csv`.

## Known gaps / honesty
- LCSC numbers are from memory of common JLCPCB parts and were not live-verified during this run; all codes were then spot-checked against LCSC product pages during the run: ATtiny85 C89852, LED C84256, 330R C23138, 10k C25804, 100nF C14663, 1x2 header C124375 and 2x3 header C65114 all matched their descriptions.
- Schematic uses net labels on pin stubs rather than drawn wiring; it is netlist-correct but less readable.
- No ground pour (point-to-point ground); acceptable for <10 mA.
