# 07-matchgroup-test — DECISIONS (INCOMPLETE DESIGN; read the gap list first)

## Known gaps (honest status)
- **PCB is NOT fully routed.** After autorouting (Freerouting) 9 connections remain unrouted (KiCad DRC `unconnected_items`=9, plus a few dangling vias/tracks and 3 clearance violations). Not fab-ready.
- **R4/R5 (length matching) are NOT met.** No length tuning was done. Routed lengths are far from the 5 mm group / 10 mm-to-clock limits (spread tens of mm in every group; some nets incomplete/0 length). R4 and R5 fail.
- R7: data class was restricted to F.Cu/In2, address/control to F.Cu/In3/B.Cu, but F.Cu is shared, so separation is not guaranteed; clock 3-width spacing (0.45 mm) was requested from the router but not verified.
- Silkscreen DRC warnings (silk over copper/overlap) not cleaned up. No 3D models/ courtyards checked beyond one overlap.
- LCSC numbers for J1/J2/J3 headers (C124378, C124374, C124375), C1779 (4.7uF), C22859 (10R) were from memory and are **unverified**. Others (C46525 MCU, C1523882 SDRAM) were confirmed by search. The SDRAM is the -6TIN (industrial) variant because it is the one with an LCSC listing.
- Regulator output cap: AMS1117 with ceramic 22uF may be marginally stable (ESR); not analysed.
- The LDO input/outputs have no verified thermal layout. Top-level custom rules (clock spacing .kicad_dru) not written.

## Design
- MCU STM32F429ZGT6 (LQFP-144, internal 1 MB flash, FMC SDRAM controller). SDRAM AS4C4M16SA-6TIN (64 Mbit = 8 MiB, x16, 166 MHz grade, TSOP-II-54). FMC pin map (AF12): A0-5 PF0-5, A6-9 PF12-15, A10-11 PG0-1, BA PG4-5, D0-15 PD14,15,0,1,PE7-15,PD8-10, NBL0/1 PE0/1, SDCLK PG8, SDNWE PC0, SDNE0 PC2, SDCKE0 PC3, SDNCAS PG15, SDNRAS PF11. Pin functions are from my recollection of the datasheet AF table and were not re-checked against it in this run.
- Clock plan (R2): HSI 16 MHz -> PLL -> HCLK 96 MHz, FMC SDCLK = HCLK/2 = 48 MHz. SDRAM grade 166 MHz, ample margin. No crystal fitted.
- Boot (R3): BOOT0 pulled low by 10k (R3) -> boots from internal flash; NRST 10k pull-up + 100 nF; PDR_ON tied to 3V3.
- Power (R9): 5 V in on 2-pin header J1 -> AMS1117-3.3 (SOT-223). Budget: MCU ~100 mA @96 MHz, SDRAM ~60 mA, LEDs 2x~2 mA, margin -> <=230 mA. LDO dissipation (5-3.3)*0.23 = 0.39 W; at SOT-223 theta_JA ~60-90 C/W (pad-dependent; copper pad area not enlarged) -> +23..35 C, Tj ~65 C at 30 C ambient (limit 125 C).
- Decoupling (R10): one 100 nF per MCU VDD pin (12), VDDA, VREF+, VBAT, and per SDRAM VDD/VDDQ pin (7), placed on bottom side under the packages; VCAP1/2 2.2 uF; VDDA filtered by 10R + 4.7 uF + 100 nF.
- Interfaces: SWD header J2 (3V3 sense, SWDIO PA13, SWCLK PA14, NRST, GND); UART header J3 (GND, TX PA9, RX PA10); LEDs D1 red FAIL (PG14), D2 green PASS (PG13) each with 1k to 3V3 (active-low drive).
- Stackup (assumed JLCPCB-like 6 layer 1.6 mm, **not confirmed against JLC's current table**): L1 35um / 0.0994 mm prepreg (er 4.1) / L2 GND / 0.0994 / L3 sig / ~1.07 core / L4 sig / 0.0994 / L5 3V3 / 0.0994 / L6 35um. Bus width 0.16 mm all layers: IPC-2141 microstrip L1/L6 ~48 ohm; embedded L3/L4 ~52 ohm (both inside +/-10 %). Estimates only.
- Planes: In1 = GND, In4 = +3V3 (zones, no routing on them). Only through vias 0.6/0.3 mm (R14).

## Files
`lib/` holds the generator scripts (model.py etc.); no custom symbols/footprints (KiCad stock libraries used). Schematic ERC: 0 violations. Fab outputs in fab/ were generated from the final PCB; bom.csv/cpl.csv match it.
