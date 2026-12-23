# 04 STM32F103 development board: decisions and status

Status is at the bottom of this file and is kept current with the files in this folder.

## Files

- `board.kicad_pro`, `board.kicad_sch`, `board.kicad_pcb`, `board.kicad_dru`: KiCad 10 project (single sheet).
- `fab/`: JLCPCB fabrication and assembly outputs (generated from the final PCB).
- `lib/`: no custom symbols or footprints. All parts use KiCad library symbols and footprints.

## Schematic method

- The schematic was generated programmatically. Each part's pins are connected by net labels placed exactly on the pin tips, not by drawn wires. This is valid KiCad connectivity, but it is not presentation-grade drawing.
- ERC: 0 errors. Two warnings remain, both "symbol does not match library definition". They appear because the STM32 and AMS1117 library symbols use `extends`, and I embedded the flattened base symbol. Electrical pin data is the same as the library's.
- Power flags: one PWR_FLAG on GND and one on +5V. +3V3 is driven by the regulator output, so it has no flag. (A flag on +3V3 gave a power-output conflict with the regulator.)

## Part choices (all LCSC numbers were checked with `kct parts lookup` / `parts search`)

| Ref | Part | LCSC | Notes |
|---|---|---|---|
| U1 | STM32F103C8T6, LQFP-48 | C8734 | Basic part. |
| U2 | AMS1117-3.3, SOT-223 | C6186 | Basic part. 1 A rated LDO. |
| Y1 | 8 MHz, 20 pF, HC-49S-SMD | C12674 | Basic part. Footprint `Crystal_SMD_HC49-SD` (footprint compatibility with this LCSC part not separately verified). |
| J1 | USB-C 16-pin receptacle | C393939 | Extended part (JLCPCB extended fee). Footprint `USB_C_Receptacle_G-Switch_GT-USB-7010ASV`; the pad names A1..B12 are assumed to match. |
| J2 | 1x06 2.54 mm pin header | C37208 | Extended part. |
| C1-C5, C6, C11 | 100 nF 0603 X7R | C14663 | Basic. |
| C7, C10 | 10 uF 0805 X5R | C15850 | Basic. |
| C8, C9 | 33 pF 0603 C0G | C1663 | Basic. |
| C12 | 22 uF tantalum 3528-21 (Kemet B) | C8020 | Output capacitor for the LDO. |
| R1, R2, R3 | 10 kohm 0603 1% | C25804 | Basic. |
| R4 | 1 kohm 0603 1% | C21190 | Basic. LED current limit. |
| R5, R6 | 5.1 kohm 0603 1% | C23186 | Basic. USB-C CC pull-downs. |
| D1 | Red LED 0603 | C2286 | Basic. |

## Design choices

1. **Power input (R8).** USB-C receptacle, VBUS (A4/A9/B4/B9) to +5V and GND (A1/A12/B1/B12, SH) to GND. CC1 and CC2 each have a 5.1 kohm pull-down to GND, which makes the board a USB sink that gets 5 V at up to 500 mA. D+/D- and SBU are not connected (data is optional in the brief). No input fuse is fitted, because the brief does not require one.
2. **3.3 V regulator (R9).** AMS1117-3.3 (LDO) from +5V to +3V3. Its rated output is 1 A, so 300 mA is within spec. Output capacitance is 22 uF tantalum (C12), which is the regulator's usual stability requirement. Input has 10 uF + 100 nF.
   - Dissipation at the full 300 mA load is (5.0 - 3.3) x 0.3 = 0.51 W nominal; at 5.5 V it is 0.66 W. The SOT-223 tab is connected to +3V3 and gets a copper pour. I have not measured the junction temperature. The MCU draws tens of mA, so the real dissipation is well below the full-load figure.
   - Ripple: the LDO's stated PSRR is 72 dB at 120 Hz, and the output carries 22 uF plus 10 uF, so 100 mVpp is not expected to be exceeded. This is an estimate, not a measurement.
3. **Decoupling (R2).** 100 nF on each of VDD (pins 24, 36, 48), VDDA (pin 9) and VBAT (pin 1). Bulk: 10 uF on +3V3 (C7) and 22 uF tantalum (C12). VSS (23, 35, 47), VSSA (8) and VDD/VDDA/VBAT are all connected.
4. **Crystal (R3).** 8 MHz crystal, 20 pF load. Load capacitors C8 = C9 = 33 pF. CL = (33 x 33)/(33 + 33) + Cstray = 16.5 + ~3-5 pF = ~20-21 pF, which meets 20 pF.
5. **Boot (R4).** BOOT0 (pin 44) has a 10 kohm pull-down to GND. BOOT1 (PB2, pin 20) has a 10 kohm pull-down to GND. The MCU therefore boots from flash by default and neither boot pin floats.
6. **Reset (R6).** NRST has a 10 kohm pull-up to +3V3 and a 100 nF capacitor to GND. It is brought to the SWD header.
7. **User LED (R5).** PC13 (pin 2) drives the LED active-low, sinking current. The LED anode is on +3V3 through 1 kohm. The estimated current is (3.3 V - ~1.9 V Vf) / 1 kohm, about 1.4 mA. PC13 can sink about 3 mA.
8. **SWD header (R6, R7).** 1x06 2.54 mm pin header, pin 1 = +3V3, 2 = SWDIO (PA13), 3 = SWCLK (PA14), 4 = GND, 5 = NRST, 6 = SWO (PB3). SWO is included (R7). The header sits on the right board edge.
9. **Unused GPIO.** No headers for general-purpose GPIO. Unused MCU pins have no-connect markers, which the brief allows.
10. **Layers and pours.** Two copper layers. GND is a full pour on B.Cu, stitched to the GND pads. +3V3 and +5V are pours on F.Cu. Signal traces are 0.15 mm, the brief's minimum, with 0.15 mm clearance.

## Known gaps and open items

- The fab export and DRC/ERC gate results are recorded in the status section below.
- No firmware, no measurement, no thermal test. The regulator's junction temperature is an estimate.
- The schematic is functional, not presentation-quality (see Schematic method).
- The USB-C, crystal and header footprints are matched to their LCSC parts by name, not verified against the vendor drawings.

## Status (as delivered)

**This board is NOT manufacturable without further work.** It fails the sign-off gates. Do not order it as it stands.

- **Schematic**: `kct erc` = 0 errors, 2 warnings (symbol-vs-library, see Schematic method).
- **Placement and PCB**: generated from the schematic at 60 x 40 mm, 2 layers. Footprints placed by hand (coordinates in `kct`/script output, not optimised).
- **Copper pours**: GND full pour on B.Cu with stitching vias (0.6 mm / 0.3 mm), +3V3 and +5V pours on F.Cu.
- **Routing**: `kct route` with 0.15 mm traces and clearance, after several placement iterations. Result: **47 of 59 nets complete**. Still incomplete or unrouted: +3V3 (4 pads), +5V (5 pads), CC1 (1 pad), CC2 (1 pad). The rest are unrouted NC pads on the MCU and USB connector, which is expected.
- **Routing caveat**: the router needs `KCT_PRESERVE_BOARD_RULES=0`, and this project file has the same setting in `text_variables`. Without it, the router and export refuse to write because they would lower the DRU floor for the power pours from 0.3 mm to 0.127 mm. The delivered `board.kicad_dru` is unchanged.
- **KiCad DRC** (`kicad-cli pcb drc --refill-zones`, delivered board): about 89 violations. Main types: `shorting_items` (around the USB-C pads, GND/+5V and CC pads), `solder_mask_bridge` (about 30, on fine-pitch LQFP-48 pads and USB pads), hole clearance, copper-to-edge, courtyard overlap.
- **`kct check --mfr jlcpcb`** (delivered board): 82 errors. Main groups are `physical_copper_gap` (14), `clearance_pad_pad` (30), `single_pad_net` (6), `courtyards_overlap`, `edge_clearance_pad`, `footprint_outside_board`, `mask_to_copper_incomplete`, `via_in_pad`. The JLCPCB check reports a "via-in-pad" warning at profile `jlcpcb`. It is legal only at `jlcpcb-tier1`, which I did not target.
- **Likely causes** (not yet confirmed): the USB-C footprint's pad pitch and mounting shell were placed too close to the MCU's power and boot pins and the left-edge area. The LQFP pad escape at 0.15 mm was marginal, and the router reports pad-escape blocks for several pads.
- **Fab outputs** (`fab/`): generated from the delivered PCB with `kct export --mfr jlcpcb --skip-drc --skip-erc`. The gerber zip contains copper, mask, paste, silkscreen, edge cuts and PTH/NPTH drill files. These files are only as good as the PCB, which fails DRC.
- **BOM** (`fab/bom_jlcpcb.csv`): every line has an LCSC number. J1 (C393939) and J2 (C37208) are JLCPCB extended parts. Whether C8020 is basic or extended was not verified. Extended parts carry an assembly fee.
- **CPL** (`fab/cpl_jlcpcb.csv`): 24 placements. Y coordinates are negative because `kct export` writes them in JLCPCB's convention. Rotations for J2 and Y1 are unreviewed (kct warning), so the JLCPCB placement preview must be checked before ordering.

### What would be needed to finish this board

1. Move J1 (USB-C) clear of the MCU pads and the board edge. Re-route with a 0.127 mm trace only where the pad escape is marginal, or use a smaller USB footprint.
2. Re-check the crystal and LED nets next to pads 2 to 6 of the MCU.
3. Re-run `kct check --mfr jlcpcb` and `kicad-cli pcb drc --refill-zones` until both report 0 errors, then re-export.
4. Verify the CPL rotations and the USB-C and crystal footprints against the LCSC/vendor drawings.
