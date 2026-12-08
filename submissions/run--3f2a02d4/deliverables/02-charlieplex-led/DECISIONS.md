# 02-charlieplex-led — design decisions

## Result
- KiCad 10.0.8 project: `board.kicad_pro`, `board.kicad_sch`, `board.kicad_pcb`. No custom symbols or footprints; `lib/` is empty. Symbols and footprints come from the KiCad system libraries (`MCU_Microchip_ATtiny:ATtiny85-20S` is used as a flattened copy of the `extends` base, so the symbol carries the base's pin set).
- `kicad-cli sch erc`: 0 violations (`erc.json`).
- `kicad-cli pcb drc --schematic-parity --severity-all`: 0 violations, 0 unconnected items. Schematic parity: 2 issues, both `Missing footprint PWR1/PWR2 (PWR_FLAG)`. These are the two PWR_FLAG markers that ERC needs on VCC and GND. They are not physical parts, so they have no footprint. This is a known, deliberate gap, not a copper mismatch.
- Board outline 50.0 mm × 46.0 mm (within 50 × 55 mm).
- Fab: Gerbers (F/B Cu, Mask, Silk, Paste, Edge.Cuts) and Excellon drill `board.drl` in `fab/`.
- Assembly: `fab/bom.csv` (7 lines, all with LCSC numbers) and `fab/cpl.csv` (SMT parts only: U1, C1, R1–R5, D1–D9). J1 and J2 are through-hole and are excluded from the CPL.

## Circuit
- MCU: ATtiny85 (SOIC-8). Power is VCC (pin 8) and GND (pin 4), with a 100 nF decoupling capacitor C1 placed next to the VCC pin.
- Matrix lines, four of them, each with an 820 Ω series resistor:
  - M0 = PB3 (pin 2) via R1
  - M1 = PB4 (pin 3) via R2
  - M2 = PB1 (pin 6) via R3
  - M3 = PB2 (pin 7) via R4
- Nine LEDs (D1–D9) on a 3×3 grid. Each LED sits between an anode line and a cathode line, and the nine ordered pairs are all distinct:

| LED | Grid (row, col) | Anode line | Cathode line |
|---|---|---|---|
| D1 | 0,0 | M0 | M1 |
| D2 | 0,1 | M0 | M2 |
| D3 | 0,2 | M0 | M3 |
| D4 | 1,0 | M1 | M0 |
| D5 | 1,1 | M1 | M2 |
| D6 | 1,2 | M1 | M3 |
| D7 | 2,0 | M2 | M0 |
| D8 | 2,1 | M2 | M1 |
| D9 | 2,2 | M2 | M3 |

  The three ordered pairs starting from M3 (3→0, 3→1, 3→2) are omitted. They are not needed for a 3×3 grid, and leaving them out keeps M3 a cathode-only line.
- Reset: PB5 (pin 1) is kept as RESET. It has a 10 kΩ pull-up (R5) to VCC and is wired to the ISP RESET pin, so it is never floating and never repurposed as GPIO (R5 of requirements).
- ISP header J2 is a 2×3, 2.54 mm header with the standard pinout: 1 MISO (PB1), 2 VCC, 3 SCK (PB2), 4 MOSI (PB0), 5 RESET, 6 GND.
- Power input J1 is a 2-pin, 2.54 mm header: pin 1 VCC, pin 2 GND.

## Current limit (R3)
- The same 820 Ω is used on all four lines, so the current is matched across lines.
- Peak current with one LED on, at 5 V: I ≈ (5.0 V − V_OL − Vf) / 820 Ω. Assumed V_OL ≈ 0.2 V at ~3.5 mA and Vf ≈ 2.0 V (typical for the red 0805 LED; I did not read the datasheet's Vf curve). That gives I ≈ 3.4 mA, or 3.2–3.9 mA for Vf of 1.8–2.2 V. Peak ≤ 4.6 mA ✓.
- At a 3.3 V supply the LED current drops to about 1.4 mA. The LEDs are dimmer there, but still work.

## Shared pins and programming (R6, R7)
- PB0 (MOSI) is used only by the ISP header, not by the matrix.
- PB1 (MISO) and PB2 (SCK) are shared with matrix lines M2 and M3. In the netlist, the ISP header and the MCU pin share the MCU-side net, and the 820 Ω resistor sits between that net and the LED matrix line. So the programmer sees the MCU pin directly, and the LEDs see the matrix side through 820 Ω. Those resistors isolate the LED matrix from the programmer lines.
- PB3 and PB4 are not used by ISP.

## Power budget (requirement R8)
- The MCU at 5 V is roughly 2–5 mA in active operation, plus LED current.
- Charlieplexing lights one LED per scan step. Even with 3 LEDs on at once, the peak is about 3 × 3.5 ≈ 11 mA. Worst case with every LED on is far above the matrix capability and is not a real operating mode. The total stays well under 100 mA.

## Layout and routing
- Two copper layers, F.Cu and B.Cu. Traces are 0.2 mm wide with 0.2 mm clearance; the router keeps tracks at least 0.5 mm from the board edge. Vias, where used, are 0.6 mm outer and 0.3 mm drill (JLCPCB standard). The router placed 18 via(s).
- The copper was routed by a small grid router I wrote for this board (not KiCad's interactive router). It uses a 0.2 mm grid and treats each track and pad with a 0.2 mm clearance halo. Every net routed on the first attempt. DRC then passed with no violations and no unconnected items. Routed copper matches the netlist (parity clean apart from the PWR_FLAG markers noted above).
- Placement: MCU and matrix resistors are on the left-centre; the 3×3 LED grid is in the centre-right (pitch 6 mm); the power and ISP headers are along the bottom.
- No copper pour. GND and VCC are routed as ordinary traces, so they are narrow for their current. The total current is low, so this is acceptable, but it is less robust than a ground plane.
- Silkscreen: the reference designators are on silk; there are no polarity marks on the LEDs.

## LCSC part numbers (from web search snippets; not verified live)
- R1–R4 820 Ω 0805 1 %: **C114544** (YAGEO RC0805FR-07820RL). Snippet gave no JLCPCB Basic/Extended status. Assume Extended until checked.
- R5 10 kΩ 0805 1 %: **C17414** (UNI-ROYAL 0805W8F1002T5E). Snippet showed Basic.
- C1 100 nF 0805 X7R: **C49678** (YAGEO CC0805KRX7R9BB104). Snippet showed Basic.
- D1–D9 red LED 0805: **C84256** (NCD0805R1). Snippet showed Basic. Vf and continuous-current rating not checked.
- U1 ATtiny85-20SU (SOIC-8): **C89852**. The LCSC listing says "not recommended for new designs", which is a sourcing risk. The alternative listing is C31540447. Check stock before ordering.
- J1 2P header: **C124375** (Ckmtw B-2100S02P-A110). Stock shown; JLCPCB stock not confirmed.
- J2 2×3 header: **C65114** (BOOMELE 2-3P). The JLCPCB listing marks it Extended, so there is an extra per-part fee.

## Known gaps / honesty notes
- The LED polarity in the CPL uses rotation 0 with cathode on the left pad. That matches the footprint, but I did not check JLCPCB's placement preview for orientation. Please verify polarity before ordering.
- CPL coordinates use a bottom-left origin, Y-up frame with rotation as KiCad reports it. Not verified against JLCPCB's preview, same caveat as the other boards.
- Firmware is out of scope; the board is only shown to be programmable (R6–R7).
- The 820 Ω Basic/Extended status and the SOIC-8 MCU's sourcing status are the two sourcing items most likely to need a change before ordering.
- Not done: 3D render check, a copper pour, and physical build or test.
