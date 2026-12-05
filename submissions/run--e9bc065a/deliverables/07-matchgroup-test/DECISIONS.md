# 07-matchgroup-test — design decisions (**INCOMPLETE BOARD, NOT FAB-READY**)

I attempted this board in the last part of a 60-minute session. **The schematic is complete. The PCB is placed and only partly autorouted, and length matching was not done.** The specific gaps are listed below.

## Schematic (complete)
- **MCU:** U1 is an **STM32F429ZGT6** (LQFP-144, C46525). Its FMC has an SDRAM controller.
- **SDRAM:** U2 is an **IS42S16400J-7TLI** (64 Mbit = 8 MiB, ×16, 4 banks, 12-bit row / 8-bit column, TSOP-II-54, C2979137) on FMC SDRAM bank 1 (SDNE0/SDCKE0).
- **FMC pin map** (standard STM32F429 FMC alternate functions):
  - A0–A11: PF0–PF5, PF12–PF15, PG0, PG1.
  - BA0/BA1: PG4/PG5.
  - D0–D15: PD14, PD15, PD0, PD1, PE7–PE15, PD8, PD9, PD10.
  - NBL0/NBL1 → LDQM/UDQM. Both byte lanes are independently maskable.
  - SDCLK: PG8. SDNCAS: PG15. SDNRAS: PF11. SDNWE: PC0. SDCKE0: PC3. SDNE0: PC2.
  - Every address, bank, data, mask, clock and command signal is connected, so the whole 8 MiB is addressable.
- **Clock plan:** an 8 MHz HSE crystal (Y1) → PLL → HCLK 96 MHz → SDCLK = HCLK/2 = **48 MHz**.
- **Boot:** BOOT0 has a 10 kΩ pull-down, so the part boots from internal flash. NRST has 100 nF, and the internal pull-up is used. PDR_ON is tied to 3V3.
- **Debug and comms:**
  - SWD header J2 (1×6): 3V3 sense, SWCLK, GND, SWDIO, NRST, SWO.
  - UART header J3: GND, TX (PA9), RX (PA10), at 3.3 V logic.
  - PASS and FAIL LEDs on PG13 and PG14.
- **Power:**
  - J1 brings in 5 V. U3, an AMS1117-3.3 (SOT-223), makes 3V3.
  - Board current is ≤ 230 mA. LDO dissipation is (5.25 − 3.3) V × 0.23 A ≈ 0.45 W, about a 40 °C rise in SOT-223, which is OK at 0–30 °C ambient.
  - Every VDD pin of the MCU and every VDD/VDDQ pin of the SDRAM has its own 100 nF cap.
  - VCAP1 and VCAP2 each have 2.2 µF.
  - VDDA/VREF+ are fed through a ferrite bead with 1 µF + 100 nF (analog supply filtered).

## PCB (incomplete)
- 86 × 70 mm, generated as **4 layers**: In1 = dedicated unbroken GND plane, In2 = dedicated 3V3 plane, with no signals on either. Signals are on F.Cu/B.Cu only. Vias are ordinary through vias.
- **Not done or not met:**
  - Many bus nets are probably left unrouted by the grid autorouter. See the DRC unconnected count below.
  - **No length matching** was performed for any of the four groups.
  - There is no 50 Ω impedance calculation or trace-width setting. Tracks are 0.15 mm, which is *not* 50 Ω on the JLC04161H-7628 stack. Roughly 0.35 mm would be needed on L1 over L2.
  - There is no clock-spacing rule and no data/address separation.
  - Decoupling caps are placed in a rough ring, not at their individual pins.
- This board needs a manual layout pass before it can be fabricated.

## Final check results
- kicad-cli DRC with schematic parity: **0 DRC errors, 0 parity issues, but 40 unconnected items**. The autorouter could not complete most of the FMC bus and some SWD, UART and LED nets around the LQFP-144.
- ERC: 0 errors.
- **This board is not manufacturable as-is.** The Gerbers, BOM and CPL are generated from the current partial PCB, so they reflect that state.
