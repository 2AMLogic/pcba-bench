# 02-charlieplex-led — Decisions

## Design
- MCU: ATtiny85-20SU, SOIC-8 208 mil (LCSC C89852). Runs from its internal 8 MHz RC oscillator, so there is no crystal (firmware/fuse choice).
- Matrix lines: L1 = PB1 (pin 6, also ISP MISO), L2 = PB2 (pin 7, also ISP SCK), L3 = PB3 (pin 2), L4 = PB4 (pin 3). PB0/MOSI (pin 5) is used only by ISP; PB5/RESET (pin 1) stays as reset.
- Each MCU pin reaches its matrix node through its own 470 Ω resistor (R1–R4, identical, so limiting is matched on all four lines).
- LEDs D1–D9 (red 0603 KT-0603R, C2286, Vf 1.8–2.4 V, 20 mA max). Each (anode line → cathode line) pair is distinct:
  D1 L1→L2, D2 L2→L1, D3 L1→L3, D4 L3→L1, D5 L1→L4, D6 L4→L1, D7 L2→L3, D8 L3→L2, D9 L2→L4.
  The PCB places them as a 3×3 grid with 8 mm pitch, D1–D3 in the top row.
- Peak LED current: the path is two 470 Ω resistors plus one LED. At 5 V with the minimum Vf of 1.8 V: (5 − 1.8)/940 = 3.4 mA ≤ 4.6 mA (2.9 mA at a typical 2.0 V). At 3.3 V: ≈1.5 mA (dim but visible).
- Reset: 10 kΩ pull-up (R5) to VCC, also wired to ISP pin 5. RSTDISBL must not be programmed (noted for firmware). There is no reset capacitor, so ISP reset is not slowed.
- Decoupling: 100 nF (C1) right at VCC pin 8, plus 4.7 µF (C2) bulk.
- ISP header J2 (2×3, 2.54 mm, C492420) uses the standard pinout: 1 MISO(PB1), 2 VCC, 3 SCK(PB2), 4 MOSI(PB0), 5 RESET, 6 GND. Silk "ISP"; pin 1 has the square pad.
- Power J1 (1×2 2.54 mm, C492401): pin 1 VCC, pin 2 GND, silk labelled.

## Why ISP still works with the shared pins (R7)
- During programming the AVR holds RESET low, so PB3/PB4 are high-Z. The only load the matrix puts on SCK/MISO is the antiparallel LED pair D1/D2 between L1 and L2, through 470 Ω + 470 Ω. That is at most (5 − 1.8)/940 ≈ 3.4 mA. LED chains through L3/L4 go to high-Z pins and carry no DC current.
- MOSI (the line the programmer drives most) is not shared at all.
- The 470 Ω series resistors also keep the LED capacitance off the ISP lines. Logic levels on SCK/MISO stay valid with a few mA of load from a typical programmer (e.g., an AVRISP mkII or USBasp driver). If a programmer with weak, high-series-resistance outputs is used, the SCK clock may need to be slowed (normal practice anyway: SCK < fCPU/4).

## Current budget (R8)
- MCU ≈ 5 mA at 8 MHz/5 V. Charlieplexing lights one LED at a time at ≤ 3.4 mA. Total < 10 mA, well under 100 mA.
- ATtiny85-20 runs from 2.7–5.5 V, which covers the 3.3–5.0 V supply.

## Verification
- kicad-cli DRC: 0 violations / 0 unconnected. ERC: 0. LVS clean. All 12 nets complete. Tracks are 0.2 mm; clearance rule ≥ 0.2 mm.
- Fab outputs regenerated from the final PCB.

## Known gaps
- No GND pour. Low-speed board, all ground connections are routed tracks.
- No mounting holes. The headers are through-hole and need hand soldering.
