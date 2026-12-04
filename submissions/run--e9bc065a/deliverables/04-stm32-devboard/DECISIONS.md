# 04-stm32-devboard — design decisions

## Circuit
- **MCU:** U1 is an STM32F103C8T6 (LQFP-48, C8734). All supply pins are connected:
  - VDD pins 24, 36 and 48 and VBAT (pin 1) go to +3V3.
  - VDDA (pin 9) is fed from +3V3 through a ferrite bead (FB1, BLM18PG221, C80165).
  - VSS pins 23, 35 and 47 and VSSA (pin 8) go to GND.
- **Decoupling:**
  - 100 nF at each VDD (C3, C4, C5, C6). C6 sits near VBAT/VDD_3.
  - 100 nF + 1 µF on VDDA (C7, C8).
  - Bulk: 22 µF 1206 on +3V3 (C2) and 10 µF on VBUS (C1).
- **Clock:** Y1 is an 8 MHz 3225 crystal (C57131) on PD0/PD1 (OSC_IN/OUT), with 20 pF C0G load caps (C9, C10).
  - *Assumption:* crystal CL ≈ 12–13 pF plus about 3 pF stray, so 2·(CL − Cs) ≈ 20 pF. I did not check the crystal datasheet's CL. If CL differs, change C9/C10.
  - With this crystal the PLL can reach 72 MHz (8 MHz × 9).
- **Boot:** BOOT0 has a 10 kΩ pull-down (R3) and BOOT1/PB2 a 10 kΩ pull-down (R4), so the part boots from main flash and neither pin floats.
- **Reset:** NRST has 100 nF to GND (C11) plus the internal pull-up. SW1 (TS-1187A) is the reset button, and NRST also goes to SWD pin 5.
- **User LED:** +3V3 → R5 (1 kΩ) → D1 (red 0603, C2286) → PC13. It is active-low, and PC13 sinks about 1.3 mA, well within PC13's 3 mA sink limit.
- **Power input:** J1 is a USB-C receptacle (HRO TYPE-C-31-M-12, C165948), used for power only.
  - CC1 and CC2 each have their own 5.1 kΩ Rd (R1, R2), so a C-to-C host supplies 5 V.
  - The D+/D− pins are unconnected (USB data is optional).
- **LDO:** U2 is an AMS1117-3.3 (SOT-223, C6186). It is rated 3.3 V ±1.5 % (±5 % required) and 1 A, which covers the ≥ 300 mA requirement.
  - Worst-case dissipation is (5.5 − 3.3) V × 0.3 A = 0.66 W. With θJA ≈ 90 °C/W (SOT-223, modest copper) that is a 59 °C rise, so Tj ≈ 85 °C at 25 °C ambient, which is OK (max 125 °C).
  - Ripple is set by the LDO PSRR with 22 µF on the output. USB ripple is typically < 100 mV, so the output ripple should be far below 100 mV p-p. This is not measured.
  - **Caveat:** AMS1117 dropout is about 1.0–1.1 V. At the 4.5 V input minimum and full 300 mA load, the output may sag slightly below 3.3 V (still above 3.135 V = −5 % at typical dropout). A lower-dropout LDO (for example an AP2112K at 600 mA) would give more margin.
- **SWD header:** J2 is a 1×6 2.54 mm male header (C124380) at the right board edge. Pinout: 1 +3V3 (VTref), 2 SWCLK (PA14), 3 GND, 4 SWDIO (PA13), 5 NRST, 6 SWO (PB3). The pinout is printed on the silkscreen.

## PCB
- 58 × 38 mm, 2 layers. Default tracks are 0.2 mm, +3V3 is 0.3 mm and VBUS 0.6 mm, with 0.15 mm clearance. Vias are 0.6/0.3 mm.
- There are GND pours on both layers, and GND pads connect to them through short via fanouts.
- No special fab options are needed (LQFP-48 at 0.5 mm pitch escapes with 0.2/0.15 mm rules).
- kicad-cli DRC with schematic parity: 0 errors, 0 unconnected items, 0 parity issues. ERC: 0 errors.

## Known gaps
- I did not adjust `cpl.csv` rotations for JLC offsets, and Y values are negative (KiCad Y-up). Check LQFP, SOT-223 and LED orientation in JLC's preview.
- The schematic uses net labels instead of wires.
- I did not hand-optimise placement. The decoupling caps are within about 2–4 mm of their pins.
