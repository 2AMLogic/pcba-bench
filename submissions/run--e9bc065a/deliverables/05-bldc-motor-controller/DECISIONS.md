# 05-bldc-motor-controller — design decisions

## Architecture
- **Bridge:** U1 is a TI **DRV8313PWPR** (HTSSOP-28 PowerPAD, C92482). It has three independent half-bridges, 8–60 V, 2.5 A peak per output. Each half-bridge has its own **INx (PWM)** and **ENx (enable)** input, which matches "PWM and enable per half-bridge".
  - The exposed pad (pin 29) is soldered to GND using the `_ThermalVias` footprint variant, with vias into the L2 GND plane and the B.Cu GND pour.
  - Thermal: R_DS(on) is about 0.24 Ω per FET (HS + LS). At 0.5 A per phase that is ≈ 0.12–0.2 W, against θJA ≈ 30 °C/W, so the rise is under 10 °C.
  - **The DRV8313 KiCad symbol is custom** (`lib/board_lib.kicad_sym`, a simple box). The pin numbers come from my recollection of the TI datasheet:
    - Pins 1–5: CPL, CPH, VCP, VM, OUT1.
    - Pins 6–10: PGND1, PGND2, OUT2, OUT3, PGND3.
    - Pins 11–15: VM, COMPP, COMPN, GND, V3P3OUT.
    - Pins 16–21: nRESET, nSLEEP, nFAULT, nCOMPO, GND, NC.
    - Pins 22–28: EN3, IN3, EN2, IN2, EN1, IN1, GND.
    - Pin 29: PAD.
  - **I did not verify this pinout against the datasheet during the run. Check it before fabrication.**
- **MCU:** U2 is an **ATmega328P-AU** (TQFP-32, C14877), 5 V, internal 8 MHz RC. Programming is through the standard 2×3 AVR ISP header J5.
  - Phase control:
    - IN1 = PD6/OC0A, IN2 = PD5/OC0B, IN3 = PB1/OC1A (hardware PWM).
    - EN1 = PB0, EN2 = PD7, EN3 = PD4.
    - DRV nRESET = PB2.
  - Hall inputs: HA, HB and HC go to PC0, PC1 and PC2 (pin-change interrupts). Each has a 4.7 kΩ pull-up to +5V (R8–R10), so open-drain Hall sensors work. The inputs accept 5 V logic.
  - Speed demand: RV1, a 10 kΩ Bourns 3296W trimmer between +5V and GND, feeds its wiper to ADC6 with a 100 nF filter cap.
  - Fault LED: PC4 → 1 kΩ → red LED.
  - Driver nFAULT → PD3/INT1, with a 10 kΩ pull-up to V3P3OUT.
- **Current sense and fault:**
  - PGND1, PGND2 and PGND3 are joined (net ISENSE) and return to GND through a **0.1 Ω 1206 shunt** (R1).
  - ISENSE → 1 kΩ/1 nF RC → DRV8313 **COMPP**.
  - COMPN = 3.3 V × 1k/(33k+1k) = **97 mV**, from V3P3OUT. The trip point is 0.97 A ≈ **1 A nominal**.
  - The comparator output nCOMPO (open drain, 10 kΩ pull-up to 3V3) goes to **PD2/INT0**, an interrupt-capable input.
  - In the ISR, firmware pulls EN1–EN3 low and/or asserts nRESET to shut the bridge down. The shutdown path is through the MCU; there is no hardware latch.
  - The ATmega reads the 3.3 V-level open-drain signals as high, since VIH = 0.6 × 5 V = 3.0 V. The margin is small.
- **RUN interlock:**
  - J4 (2-pin) carries +5V and RUN. The external switch connects RUN to +5V. R7, a 10 kΩ pull-down, keeps RUN low when the switch is open.
  - RUN drives the DRV8313 **nSLEEP**. With the switch open the driver is held asleep in hardware, with all outputs Hi-Z, so the motor cannot run.
  - RUN is also read by the MCU on PC3.
- **Power input:**
  - J1 is a 5.08 mm 2-pin terminal (VIN, GND).
  - Then F1, a 1.5 A-hold PTC (1812, 33 V).
  - Then D1, an SS34 series Schottky (40 V 3 A), for **reverse-polarity protection**. It drops about 0.4 V at 1 A, about 0.4 W.
  - On VM: D2, an SMBJ26A TVS (26 V standoff, clamps at about 42 V; the DRV8313 is rated 65 V).
  - Bulk: C1, 100 µF **50 V** aluminium electrolytic, about 2× margin over 24 V.
  - Each VM pin also has 100 nF 50 V.
- **5 V rail:** U3 is an L78M05 in DPAK (35 V input max, 500 mA). It supplies the MCU, the Hall sensors (≥ 20 mA available) and the pull-ups.
  - Worst case at 24 V: (24 − 0.4 − 5) V × ~45 mA ≈ 0.85 W. With θJA ≈ 50–60 °C/W on the DPAK pad, the rise is about 50 °C, so Tj ≈ 75–100 °C at room temperature, under the 150 °C limit.
  - **Caveat:** the TVS clamp voltage (~42 V) is above the L78M05's 35 V absolute maximum during a surge.
- **Connectors:**
  - Motor: J2, 1×3 2.54 mm header (A, B, C), rated 3 A.
  - Hall: J3, 1×5 (+5V, GND, HA, HB, HC).
  - RUN: J4, 1×2.
  - ISP: J5, 2×3.
  - Power: J1, terminal block.
  - Through-hole parts (J1–J5, RV1) are hand-soldered. They are still listed in the CPL; remove them if JLC should skip them.

## PCB
- 68 × 86 mm (limit 70 × 90), 4 layers on JLC04161H-7628 with 1 oz outer copper: L2 solid GND, L3 VM (motor bus) plane, L4 GND pour.
- Phase nets are routed 0.6 mm wide, the shunt net 0.5 mm, VIN 0.8 mm, and VM is distributed on the L3 plane with via fanouts. That is ≥ 0.5 mm for the 1 A peak, which needs about 0.3 mm on 1 oz for a 10 °C rise. The router fell back to 0.2 mm near fine-pitch pins, but a post-route pass (`gen/widen_power.py`, which re-runs DRC after each change) widened all 31 such phase, shunt and input segments to at least 0.3 mm, with no new DRC errors.
- See the DRC result below.

## Final check results — NOT FAB-READY
- kicad-cli DRC with schematic parity: **0 DRC errors, 0 parity issues, 5 unconnected items**. The grid autorouter could not close these connections in the congested area around the DRV8313:
  - DRV_FAULT (U1 pin 18);
  - EN2 (U1 pin 24);
  - EN1 (U1 pin 26);
  - CPH (C4 to U1 pin 2);
  - ISENSE_F (R2 to U1 COMPP).
- ERC: 0 errors.
- These nets need a manual routing pass before fabrication.
- The Gerbers, BOM and CPL reflect the current, partially routed PCB.
- Combined with the unverified custom DRV8313 pinout (see above), treat this board as a **reviewed draft**, not a release.
