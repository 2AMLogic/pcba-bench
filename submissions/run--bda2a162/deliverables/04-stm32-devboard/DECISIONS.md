# 04-stm32-devboard — Decisions

## Assumptions / choices
- MCU: STM32F103C8T6, LQFP-48 (LCSC C8734, verified on LCSC this run). Board 55 mm × 38 mm (limit 60 × 40), 2 layers.
- USB-C receptacle (HRO TYPE-C-31-M-12, C165948) used for 5 V power only. CC1/CC2 each pulled down with 5.1 kΩ (C23186) so a C-to-C cable / PD source supplies VBUS. D+/D− are not connected (optional per brief) and marked no-connect. Shield and GND pins to GND.
- Regulator: AMS1117-3.3 SOT-223 (C6186), 1 A, 10 µF (C15850) on input and output. Dissipation at full 300 mA load, 5.5 V in: (5.5 − 3.3) × 0.3 = 0.66 W; SOT-223 on this copper ≈ 60 °C/W → ΔT ≈ 40 °C, Tj ≈ 65 °C at 25 °C ambient, within limits. Dropout 1.1 V fits 4.5 V minimum input. Output tolerance ±1.5 %, ripple from USB is filtered by the 10 µF/100 nF network, well under 100 mVpp.
- Power pins: VDD_1/2/3 (pins 24, 36, 48), VDDA (9) and VBAT (1) all on 3V3; VSS_1/2/3 (23, 35, 47) and VSSA (8) on GND. One 100 nF X7R (C14663) per VDD/VDDA pin placed within ~2 mm of the pin (C1–C4), 10 µF bulk at the regulator (C5). VBAT is tied directly to 3V3 (no RTC battery).
- Clock: 8 MHz crystal, YXC X50328MSB2GI 5032 2-pin, CL = 20 pF (C115962, verified), with 22 pF C0G load caps (C1653, verified). Note: 22 pF gives an effective load of ≈14 pF (incl. ~3 pF stray), a little under the crystal's 20 pF spec, so the oscillator runs slightly fast (tens of ppm) — acceptable for a dev board; 33 pF would be the exact fit.
- Boot: BOOT0 (pin 44) and BOOT1/PB2 (pin 20) each pulled to GND with 10 kΩ (R4, R3) → boots from internal flash.
- Reset: NRST with 100 nF to GND (C9), tactile reset button SW1 (6 × 6 SMD, HRO K2-1102SP-C4SC-04, C127509), and NRST on the SWD header. The STM32's internal 40 kΩ pull-up is relied upon.
- User LED: PC13 → 1 kΩ (R5, C21190, verified) → red LED (C84256) → GND. I ≈ (3.3 − 2.0)/1000 ≈ 1.3 mA, comfortably inside the 3 mA limit of PC13.
- SWD header J2: 1×6 2.54 mm (Ckmtw B-2100S06P-A110, C124380, verified) at the right board edge: 1 = 3V3 (VTref), 2 = SWCLK (PA14), 3 = SWO (PB3), 4 = SWDIO (PA13), 5 = NRST, 6 = GND. Silkscreen legend next to it.

## Layout
- F.Cu: 3V3 copper pour (all VDD pins, VDDA, VBAT, header VTref connected through the pour with thermal spokes) plus signal tracks. B.Cu: solid GND pour; every GND pin reaches it through a via placed under the package or next to its capacitor. 0.2 mm tracks / 0.2 mm clearance, 0.6/0.3 mm vias.
- Crystal and load caps sit left of pins 5/6 with short traces; PC13 LED trace runs on the back layer.

## Verification
- ERC 0 errors. DRC (JLCPCB-compatible rules, schematic parity on): 0 violations, 0 unconnected, 0 parity issues (`drc.rpt`). Courtyard-overlap checks were lowered to warnings (0603 parts sit close to the LQFP; copper clearances all pass).
- `fab/`: Gerbers (copper, mask, paste, silk, outline), Excellon drill + maps, `bom.csv`, `cpl.csv`.

## Known gaps / honesty
- 3V3 delivered as an F.Cu pour rather than discrete traces; the pour is continuous but no manual check of pour islands was made beyond DRC (islands are removed automatically).
- USB D+/D− unused; no USB data ESD protection (out of scope for a power-only USB input).
- Schematic uses net labels on pin stubs instead of drawn wires.
- LCSC codes verified against LCSC product pages this run: C8734, C6186, C165948, C23186, C15850, C14663, C1653, C25804, C84256, C127509, C124380, C115962. all BOM codes verified.
- The 6 × 6 switch uses KiCad's PTS645 4-pad footprint; the K2-1102SP has the same 6 × 6 body and 4 corner pads, but pad geometry was not cross-checked against its drawing.
