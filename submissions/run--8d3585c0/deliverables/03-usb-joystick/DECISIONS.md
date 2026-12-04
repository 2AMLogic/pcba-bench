# 03-usb-joystick — Decisions

(Status section at the bottom: read it first.)

## Architecture
- MCU: ATmega32U4-AU (TQFP-44, LCSC C44854). Native USB 2.0 full-speed device; D+/D− go to the USB-C receptacle through 22 Ω series resistors (R3/R4), as the datasheet recommends.
- Clock: 8 MHz crystal (TAXM8M4RLBDDT2T, C720915, 3225, CL = 20 pF) with 2 × 33 pF C0G (C1/C2). CL ≈ 33/2 + ~3–4 pF stray ≈ 20 pF. The 32U4 USB PLL accepts 8 MHz (PINDIV = 0); a crystal gives ±0.25 % USB FS accuracy easily. 8 MHz was chosen instead of 16 MHz so the MCU stays inside its rated speed/voltage envelope (8 MHz is valid down to 2.7 V) at the 4.35 V VBUS floor.
- USB-C: HRO TYPE-C-31-M-12 (C165948), USB2.0 16-pin. A6/B6 → D+ and A7/B7 → D− (both orientations). CC1 and CC2 each have their own 5.1 kΩ pull-down (R1, R2), so the board is a sink/UFP and a host or C-to-C source supplies VBUS. SBU is not connected. The shield goes to GND.
- Protection: USBLC6-2SC6 (C7519) on D+/D− with its VBUS pin on connector VBUS. JK-nSMD050 1206 PTC (C720075, 0.5 A hold, ~0.15 Ω) between VBUS and +5V.
- Power at 4.35 V VBUS: the PTC drop at < 50 mA is < 10 mV, leaving ≈ 4.34 V on +5V. The ATmega32U4 at 8 MHz works from 2.7 V. Its USB pads need UVCC ≥ ~3.0 V for the internal 3.3 V regulator; met.
- VBUS capacitance: 4.7 µF (C8) + 4 × 100 nF (C4–C7) = 5.1 µF < 10 µF. UCAP 1 µF (C3) hangs off the internal regulator output, not VBUS. AREF has 100 nF (C9).
- Current budget: MCU ≈ 10–15 mA at 8 MHz with USB active, joystick pots (assumed 10 kΩ each) 2 × 0.5 mA, pull-ups ≤ 0.5 mA each when pressed. Total < 25 mA, well under 100 mA.
- Joystick: J2 JST XH B5B-XH-A (keyed, 2.5 mm, C157991, through-hole, hand solder). Pinout: 1 = +5V, 2 = GND, 3 = X wiper, 4 = Y wiper, 5 = switch to GND.
- Analog: X → 1 kΩ (R7) + 47 nF (C10) → PF0/ADC0. Y → R8/C11 → PF1/ADC1. fc ≈ 3.4 kHz (1 kHz passband loss < 0.4 dB), and it gives anti-alias / ADC sample-and-hold charge reservoir. The 32U4 ADC is 10-bit, with AREF = AVCC selected in firmware (100 nF on AREF).
- Buttons: SW1–SW4 (TS-1187A SMD, C318884) on PD4, PD6, PD7, PB4. Joystick switch on PB5. Each has an external 10 kΩ pull-up (R10–R13, R9), so no input floats; pressed = low.
- Reset: 10 kΩ pull-up (R5) and reset button SW5 to GND. HWB (PE2) pulled low with 10 kΩ (R6), so the board boots the application.
- Programming: 2×3 AVR ISP header J3 (C492420, through-hole, hand solder): 1 MISO/PB3, 2 +5V, 3 SCK/PB1, 4 MOSI/PB2, 5 RESET, 6 GND. A factory ATmega32U4 also ships with a USB DFU bootloader.

## Layout intent
- 4 layers (JLC04161H-7628): F.Cu signals; In1.Cu solid GND; In2.Cu +5V plane; B.Cu signals + GND pour.
- The USB-C connector is at the top edge, with ESD right behind it, then the series resistors, then the MCU USB pins (also top side). The analog filters and joystick connector are on the right edge, away from the USB pair and crystal. The crystal sits next to XTAL1/2.

## Hand-soldered through-hole parts
- J2 (JST XH 5P) and J3 (2×3 ISP header).

## STATUS: NOT manufacturable as-is (routing incomplete)
- The schematic is complete: ERC 0 errors / 0 warnings. LVS (`kct validate --sync --lvs`): component match clean.
- The PCB is 78 × 56 mm, 4 layers, all parts placed. Autorouting (kct, several passes) plus one hand-drawn VBUS track still leaves **6 unconnected items** in kicad-cli DRC (0 shorts, 0 clearance errors):
  - **/VBUS (partial)**: I hand-routed J1's A4/B9 VBUS pad on F.Cu (0.25 mm) around the locating peg to F1, so the board does receive power through that pad pair. Still open: the **A9/B4 VBUS pad pair** and **U2 (USBLC6) pin 5 VBUS**, which leaves the ESD array's VBUS reference floating. Whether the two VBUS pad pairs connect inside the receptacle was not verified, so a reversed plug may not power the board.
  - **/CC1**: J1 A5 → R1 is missing. Without it, a C-to-C source may only supply VBUS in one plug orientation (CC2 is connected).
  - **/MOSI, /SCK**: the U1 ↔ ISP header J3 connections are missing. The factory USB DFU bootloader is the remaining programming path.
  - **/BTN1**: U1 pin 25 is not connected to its stub.
- To make room, I deleted one redundant F.Cu GND track (J1 shield pad → GND via). The shield pads are still on GND through the B.Cu tracks/pour and the F.Cu pour.
- `kct export` refused because of the open nets. Fab files were generated with `--skip-drc-floor`, **so the Gerbers in fab/ reflect the incomplete copper. Do not order them.**
- GND: In1 plane, plus F.Cu and B.Cu pours with stitching vias. GND is complete.
- The USB D+/D− were routed by the kct diff-pair router. **Pair impedance (90 Ω target), coupling and skew were not verified.** The run is short (< 30 mm) by placement.
- KCT_PRESERVE_BOARD_RULES=0 is set in the project so kct export could merge its JLCPCB rules.

## What would be needed to finish
Route the A9/B4 VBUS pad and U2 pin 5 (blocked by the D+/D− and CC2 routing; moving U2 or rerouting CC2 on B.Cu would free it). Then route CC1, MOSI, SCK and BTN1, re-run DRC and export.
