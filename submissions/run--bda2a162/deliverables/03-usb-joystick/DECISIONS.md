# 03-usb-joystick — Decisions (PARTIAL: schematic complete, layout NOT fully routed)

**Status: incomplete.** The schematic is complete and ERC-clean, all parts are placed on a 78 mm × 58 mm 2-layer board, and the fab outputs are generated from the board as it stands. The MCU core (power, crystal, boot, reset, SWD, LED), the fuse, the joystick connector, the X/Y RC filters, the joystick-switch pull-up and the four button/pull-up groups are routed. DRC reports 0 rule violations and **13 unconnected items**: the runs from the filters (ADC_X/ADC_Y) to PA0/PA1, from the buttons (BTN1–4) and joystick switch (JOY_SW) to PB4–PB8, the USB data path (USB_DP_C/USB_DM_C → ESD diode U3 → USB_DP/USB_DM; only the PA12-to-D+-pull-up segment is routed), and one VBUS stub at the fuse (the ESD diode's VBUS and GND pins are routed). This board would need those nets routed before it could be fabricated. It was derived from the finished 04-stm32-devboard design in the last minutes of the session.

## Circuit (as drawn)
- MCU: STM32F103C8T6 (C8734) with native USB FS; 8 MHz crystal (C115962, 5032) + 22 pF load caps so the USB clock is crystal-accurate. BOOT0/BOOT1 pulled down, NRST with 100 nF, reset button SW1, SWD header J2 (1×6: 3V3, SWCLK, SWO, SWDIO, NRST, GND) for in-circuit programming.
- USB-C receptacle J1 (HRO TYPE-C-31-M-12, C165948): CC1/CC2 each 5.1 kΩ to GND (UFP sink, works with both orientations and C-to-C cables). VBUS → F1 500 mA PTC resettable fuse (1206) → 5V → AMS1117-3.3 → 3V3. USB D+/D− from the connector pass through U3 USBLC6-2SC6 ESD array (VBUS clamp on pin 5) to PA12/PA11. R6 1.5 kΩ D+ pull-up to 3V3 (STM32F1 has no internal pull-up).
- Joystick connector J3: JST XH 2.5 mm 5-pin keyed (B5B-XH-A): 1 = 3V3 (pot supply, so wipers stay inside the ADC range), 2 = GND, 3 = X wiper, 4 = Y wiper, 5 = switch to GND. X/Y each through 1 kΩ + 100 nF (f_c ≈ 1.6 kHz, just above the 1 kHz bandwidth of interest; 150 nF would give 1.06 kHz) into PA0/PA1 (12-bit ADC). Joystick switch on PB8 with 10 kΩ pull-up (R11).
- Four tactile buttons SW2–SW5 (6 × 6 SMD, C127509) on PB4–PB7, each with a 10 kΩ pull-up (R7–R10) to 3V3 so no input floats. (Internal pull-ups could also be enabled; external ones make the state defined regardless of firmware.)
- Power budget: MCU with USB active ≈ 25–30 mA, two 10 kΩ joystick pots from 5 V ≈ 1 mA, pull-ups < 2 mA, LED 1.3 mA → ≈ 35 mA, within 100 mA. Low-VBUS case: AMS1117 dropout (≈1.1 V) at 4.35 V in gives ≈ 3.2 V; the STM32 (2.0–3.6 V) and USB still work, but a low-dropout regulator (e.g. XC6206P332 or AP2112K-3.3) would be the better choice; left as a known gap. Note the brief lists J3 pin 1 as "5 V"; it is wired to 3V3 here so the pot wipers (which go straight into the 3.3 V ADC) cannot exceed the ADC range. This deviates from the pin-1 label in the brief and is a deliberate choice, recorded here.

## Layout
- As 04: GND pour on B.Cu, 3V3 pour on F.Cu, MCU core routed. Analog filter parts (R12, R13, C11, C12) sit beside the joystick connector on the left, away from the USB/crystal region, but their traces to PA0/PA1 are unrouted. ESD diode U3 placed next to the USB connector.

## Known gaps / honesty
- Unrouted nets listed above; no USB D+/D− routing yet (should be a 90 Ω pair, short, over the ground pour).
- `fab/` outputs are generated from this unfinished board; they must not be sent to fabrication as-is.
- LCSC codes verified this run: C8734, C6186, C165948, C23186, C15850, C14663, C1653, C25804, C84256, C127509, C124380, C115962, C21190. **Not verified:** C70069 (PTC fuse), C7519 (USBLC6-2SC6), C22843 (1.5 kΩ), C144397 (JST B5B-XH-A).
- No analog-ground separation; relies on the single GND pour.
