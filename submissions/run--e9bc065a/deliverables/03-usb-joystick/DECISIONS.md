# 03-usb-joystick — design decisions

## Architecture
- **MCU:** U1 is an ATmega32U4-AU (TQFP-44, C44854). It has native USB 2.0 full-speed device support and a 10-bit ADC.
- **Clock:** Y1 is an **8 MHz** 3225 crystal (C57131) with 22 pF load caps (C8, C9). The USB PLL runs from 8 MHz, set with PLLCSR PINDIV=0 in firmware, which meets the full-speed accuracy requirement.
  - I chose 8 MHz rather than 16 MHz on purpose. The ATmega32U4 is only specified for 16 MHz above 4.5 V, while 8 MHz is valid from 2.7 V. That keeps the board in spec at the 4.35 V VBUS minimum after the PTC drop.
- **Power path:** USB-C VBUS → F1 (mSMD020, 0.2 A hold, 1812 PTC, C70107) → +5V.
  - +5V feeds the MCU VCC/AVCC/UVCC and the VBUS sense pin, and the joystick connector pin 1.
  - There is no regulator. At about 4.2 V after the PTC drop the MCU still runs fine at 8 MHz.
- **Current budget:** MCU at 8 MHz with USB is about 15 mA. Two 10 kΩ joystick pots take about 1 mA. Each closed pull-up takes 0.5 mA. The total is about 20 mA, under the 100 mA limit.
- **VBUS capacitance:** 4.7 µF (C1) plus 4 × 100 nF on +5V, about 5.1 µF in total, under 10 µF. C6 (1 µF on UCAP) is not on VBUS.
- **USB-C sink:**
  - J1 is an HRO TYPE-C-31-M-12 (C165948).
  - CC1 and CC2 each have their own 5.1 kΩ Rd to GND (R3, R4), so the board works with either cable orientation and with C-to-C cables.
  - A6/B6 are tied together as D+ and A7/B7 as D−.
  - SBU (A8/B8) is not connected.
  - The shell is tied to GND.
- **ESD:** U2 is a USBLC6-2SC6 (C7519) on D+/D−, with its VBUS pin on connector VBUS. Then 22 Ω series resistors (R1, R2) feed the MCU D+/D−.
- **Analog:** the joystick X/Y wipers go through a 1 kΩ + 100 nF RC (fc ≈ 1.6 kHz, comfortably above 1 kHz) into ADC0 (PF0) and ADC1 (PF1). AREF has a 100 nF cap and AVCC is the reference. The analog section is on the right side of the board, away from the USB/crystal section on the left.
- **Buttons:**
  - SW1–SW4 are TS-1187A tactile switches (C318884) on PD4, PD6, PD7 and PB4.
  - The joystick switch goes to PB5.
  - Every input has an external 10 kΩ pull-up to +5V and the switch pulls it to GND, so no input floats.
- **Reset:** SW5 pulls RESET to GND, and R5 is a 10 kΩ pull-up.
- **HWB:** R6 is a 10 kΩ pull-down on HWB.
- **Programming:** J3 is the standard 2×3 AVR ISP header (1 MISO, 2 +5V, 3 SCK, 4 MOSI, 5 RESET, 6 GND). It can load a USB bootloader or the application directly. This header is through-hole (C65114), as is J2, so both need a **hand-solder / THT step**.
- **Joystick connector:** J2 is a JST XH 5-pin, keyed (B5B-XH-A, C157991), with 1 = +5V, 2 = GND, 3 = X wiper, 4 = Y wiper, 5 = switch (to GND).

## PCB
- 66 × 44 mm, 4 layers on JLC04161H-7628: L1 signals, L2 solid GND plane, L3 +5V plane, L4 GND pour plus signal escapes.
- Tracks are 0.2 mm with 0.15 mm clearance, and vias are 0.6/0.3 mm. No via-in-pad, so no special fab options are needed.
- The USB connector sits on the left board edge, with the receptacle lip about 0.3 mm over the edge.
- kicad-cli DRC with schematic parity: 0 errors, 0 unconnected items, 0 parity issues. ERC: 0 errors.

## Known gaps — please read
- **The USB D+/D− pair is NOT routed as a coupled, length-matched differential pair.**
  - My grid autorouter routed D+ and D− as separate single-ended nets.
  - Measured copper lengths:
    - Connector to resistor: USB_DP 9.55 mm with 0 vias, USB_DM 12.01 mm with 2 vias.
    - Resistor to MCU: MCU_DP 6.0 mm, MCU_DM 9.4 mm.
  - Totals are about 15.6 mm (D+) and 21.4 mm (D−). Both are under 50 mm, but they are mismatched by about 6 mm, and there is no 90 Ω coupled geometry.
  - At 12 Mb/s this is electrically harmless, but **it does not meet the stated routing requirement**. The pair needs a manual reroute.
- The crystal is near the MCU (XTAL1 8.5 mm, XTAL2 6.8 mm). XTAL1 uses 2 vias, so it is not ideal.
- I did not adjust `cpl.csv` rotations for JLC offsets, and Y values are negative (KiCad Y-up). Check the USB-C, TQFP and SOT-23-6 orientation in JLC's preview.
- I generated the schematic with net labels rather than drawn wires.
- There is no firmware (out of scope).
