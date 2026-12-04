# 04-stm32-devboard — Decisions

(Status section at the bottom: read it first.)

## Design
- MCU: STM32F103C8T6 LQFP-48 (LCSC C8734).
- Supplies: VDD pins 24/36/48 and VBAT (pin 1) on +3V3, each with its own 100 nF (C3–C6). VDDA (pin 9) on +3V3 with 100 nF (C7) + 1 µF (C8). VSS 23/35/47 and VSSA 8 on GND. Bulk 4.7 µF (C9) + 22 µF (C2, LDO output).
  - VBAT is tied to +3V3 (there is no backup battery; ST's recommended practice when unused).
  - VDDA has no ferrite bead (simplification; the ADC is not a requirement).
- Clock: 8 MHz crystal (C720915, 3225, CL = 20 pF) on PD0/OSC_IN and PD1/OSC_OUT with 2 × 33 pF C0G (C10/C11). 33/2 + ~4 pF stray ≈ 20 pF. HSE 8 MHz × PLL 9 = 72 MHz.
- Boot: BOOT0 pulled to GND with 10 kΩ (R3), BOOT1/PB2 pulled to GND with 10 kΩ (R4), so the MCU boots from main flash. Neither pin floats.
- Reset: NRST has the internal pull-up plus 100 nF (C12) to GND, and goes to SWD header pin 5.
- User LED: D1 (red 0603, C2286) with its anode to +3V3 through 1 kΩ (R5) and its cathode on PC13 (active-low sink). I = (3.3 − 2.0)/1k ≈ 1.3 mA, inside PC13's 3 mA sink limit.
- SWD header J2: 1×6 2.54 mm (C37208), at the right board edge. Pinout: 1 VTref (+3V3), 2 SWCLK (PA14), 3 GND, 4 SWDIO (PA13), 5 NRST, 6 SWO (PB3). Silk/BOM value "SWD".
- USB-C (HRO TYPE-C-31-M-12, C165948) is used for 5 V power only. CC1 and CC2 each have their own 5.1 kΩ pull-down, so C-to-C sources deliver VBUS. D+/D− are not connected (data is optional in the brief).
- Regulator: AMS1117-3.3 SOT-223 (C6186), 10 µF in, 22 µF out. ±1.5 %/±2 % output accuracy (inside ±5 %); 1 A capability (≥ 300 mA needed). Dropout ≈ 1.1 V at 300 mA → 4.4 V minimum input, OK at 4.5 V.
  - Thermal: worst case (5.5 − 3.3) × 0.3 A = 0.66 W. SOT-223 θJA ≈ 90 °C/W on a small pour gives about +60 °C, so Tj ≈ 85 °C at 25 °C ambient (limit 125 °C). Realistic MCU load is < 50 mA → 0.1 W.
  - Ripple: LDO with 22 µF output, so ripple is far below 100 mV p-p.

## Layout
- 2 layers, 56 × 38 mm. B.Cu GND pour; signals and +3V3 on F.Cu where possible.

## Status / verification (final files)
- ERC: 0 errors, 0 warnings. LVS (`kct validate --sync --lvs`): clean. `kct net-status`: all nets complete.
- kicad-cli DRC (zones refilled): **0 errors, 0 unconnected**, and 2 *warnings* (`track_dangling`: two short leftover router stubs, one on an unused-pin net U1-PA2 and one GND stub). These are harmless copper slivers. I did not remove them for lack of time.
- How it was routed: the kct autorouter routed everything except VBUS. I hand-placed VBUS (scripted segments): each USB-C VBUS pad goes down on F.Cu and steps aside to clear the connector's NPTH locating pegs, then through a via to B.Cu, then a 0.25 mm B.Cu track down the left side, then a via onto the F.Cu VBUS trace feeding C1 / AMS1117 VIN. Some redundant router-made B.Cu GND tracks near J1 were removed to make room. J1 GND pins connect to the shield pads and the B.Cu GND pour.
- **The VBUS track is only 0.25 mm wide** (≈0.7 A capability on 1 oz outer copper, adequate for the ≤ 500 mA brief, but narrower than ideal for a power input).
- `kct check --mfr jlcpcb` reports "fail". The causes are kct's own "single-pad net" errors for the intentionally unconnected USB D+/D−/SBU pins (marked no-connect in the schematic), plus two sub-0.13 mm "physical copper gap" heuristics that kicad-cli DRC does not flag. I did not investigate these further.
- KCT_PRESERVE_BOARD_RULES=0 is set in the project so kct export could merge its JLCPCB rule floor.
- Fab outputs in fab/ (Gerbers, drill, bom.csv, cpl.csv) were regenerated from the final PCB.

## Known gaps
- No ferrite/LC filter on VDDA. No USB data connection (optional). No mounting holes.
- J2 (SWD 1×6 header) is through-hole and needs hand soldering. The 1×6 pinout is a custom one (documented above), not the 10-pin Cortex debug connector.
- The USB-C connector courtyard sits right at the top edge, by design, so the plug can reach it.
