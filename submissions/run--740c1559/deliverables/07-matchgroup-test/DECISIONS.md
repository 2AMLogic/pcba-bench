# DECISIONS — 07-matchgroup-test (SDRAM length-matched bus test vehicle)

## STATUS: INCOMPLETE — NOT FABRICATABLE AS DELIVERED
The schematic is complete and ERC-clean (errors 0; 3 lib_symbol_mismatch warnings because library symbols were embedded/flattened by my generator). The PCB is **not** finished:
- Autorouter (kct) left **21 of 55 nets incomplete** (22 unconnected pads), including most bus nets.
- `kicad-cli pcb drc` (last run, errors only): 86 clearance, **49 shorting_items** (e.g. +3V3/GND, VDDA/GND, +3V3/VCAP1 — caused by my decoupling-cap/via placement scheme colliding with fine-pitch pads), 20 hole_clearance, 45 solder_mask_bridge, 21 unconnected, 5 courtyard overlaps, 1 track crossing. Do not send to fab.
- Gerbers/drill/BOM/CPL in `fab/` are regenerated from this final PCB, but they inherit those defects.
- **Length-matching requirements R4, R5, R7 are NOT met** (see report). R6 only partially: widths are not uniform (see below).

## Design choices
- MCU: STM32F429ZGT6 (LQFP-144, C46525). Has the FMC SDRAM controller. FMC pins (AF12): D0..D15 = PD14,PD15,PD0,PD1,PE7..PE15,PD8..PD10; A0-5=PF0-5, A6-9=PF12-15, A10-11=PG0-1; BA0/1=PG4/5; SDNWE=PC0, SDNRAS=PF11, SDNCAS=PG15, SDCLK=PG8, SDCKE0=PC3, SDNE0=PC2, NBL0/1=PE0/PE1. These were taken from my knowledge of the datasheet alternate-function table and the KiCad symbol pin numbers; **not re-verified against the ST datasheet in this run**.
- SDRAM: IS42S16400J-7TLI (C2979137), 4M x16 = 64 Mbit = 8 MiB, TSOP-II-54, 143 MHz grade (symbol/footprint from KiCad libs). Every A0-A11, BA0-1, DQ0-15, LDQM/UDQM, CLK, CKE, CS, RAS, CAS, WE connected.
- R2 clock plan: HSI 16 MHz -> PLL -> HCLK 96 MHz, SDCLK = HCLK/2 = 48 MHz (no crystal fitted; PH0/PH1 unused). Both parts are rated well above 48 MHz (MCU 180 MHz core/90 MHz SDCLK max; SDRAM 143 MHz). Firmware out of scope.
- R3: BOOT0 pulled to GND by 10k (R3), BOOT1/PB2 pulled low by 10k, NRST has 100 nF to GND (internal pull-up used) and goes to SWD header, PDR_ON tied to 3V3. Boots from internal flash.
- R9: 5 V in on 2-pin header J1 -> AMS1117-3.3 (SOT-223) with 10 uF in, 22 uF + 2x10 uF out. Current budget (estimate, not measured): MCU @96 MHz ~60 mA, SDRAM ~50 mA, LEDs ~6 mA, total ~120-150 mA, limit 230 mA. LDO dissipation worst case (5.25-3.3)*0.23 = 0.45 W; with ~100 °C/W (SOT-223, small copper) Tj ≈ 30+45 = 75 °C < 125 °C. AMS1117 stability with ceramic-only output caps is marginal (ESR); a tantalum would be preferable — not changed.
- R10: one 100 nF per MCU VDD pin (12), VBAT, VDDA, VREF+; 1 µF extra on VDDA; 2.2 µF on VCAP1/VCAP2; one 100 nF per SDRAM VDD/VDDQ pin (7). VDDA fed through ferrite bead FB1 (600 Ω@100 MHz, 0805) from 3V3.
- R11 SWD header J2: 3V3 (VTref), SWDIO(PA13), SWCLK(PA14), NRST, GND. R12 UART J3: GND, TX (PA9), RX (PA10). R13: green PASS on PB0, red FAIL on PB1, 1k series resistors, cathodes to GND.
- Stackup (assumed JLC06161H-style 6-layer, 1.6 mm): F.Cu / In1 GND / In2 3V3 / In3 (unused, GND-referenced slow signals) / In4 GND / B.Cu. Outer prepreg 0.0994 mm, εr 4.1 (JLC 3313). Intended bus layers: F.Cu and B.Cu only (both microstrip over a solid GND plane at 0.0994 mm). `kct impedance width -p jlcpcb-3313 -z 50 -l F.Cu` gives 0.175 mm for 50 Ω. Inner dielectric thicknesses in the PCB stackup are my assumption chosen to total 1.6 mm; they don't affect outer-layer impedance.
- Planes: In1 GND zone, In2 3V3 zone, In4 GND zone (full-board pours). The router was run with `--layers 4` so it only used F.Cu/B.Cu; In3 is empty.
- Vias: all 0.6/0.3 mm plain through vias (R14 satisfied by construction; none placed in pads deliberately, but see DRC).

## Honest list of known problems
1. Routing incomplete (21 nets) and bus lengths nowhere near matched. Report (track length + 1.6 mm per via; incomplete nets show only stub copper so numbers for them are meaningless):
```
LOW spread 84.93
  D0      trk 0.65 vias 0 elec 0.65  dClk +0.00 ['F.Cu']
  D1      trk 1.82 vias 1 elec 3.42  dClk +2.77 ['B.Cu', 'F.Cu']
  D2      trk 1.82 vias 1 elec 3.42  dClk +2.77 ['B.Cu', 'F.Cu']
  D3      trk 0.65 vias 0 elec 0.65  dClk +0.00 ['F.Cu']
  D4      trk 0.65 vias 0 elec 0.65  dClk +0.00 ['F.Cu']
  D5      trk 27.08 vias 2 elec 30.28  dClk +29.63 ['B.Cu', 'F.Cu']
  D6      trk 48.52 vias 2 elec 51.72  dClk +51.07 ['B.Cu', 'F.Cu']
  D7      trk 29.44 vias 2 elec 32.64  dClk +31.99 ['B.Cu', 'F.Cu']
  DQML    trk 82.38 vias 2 elec 85.58  dClk +84.93 ['B.Cu', 'F.Cu']
UP spread 84.75
  D8      trk 47.62 vias 2 elec 50.82  dClk +50.17 ['B.Cu', 'F.Cu']
  D9      trk 24.88 vias 2 elec 28.08  dClk +27.43 ['B.Cu', 'F.Cu']
  D10     trk 39.56 vias 2 elec 42.76  dClk +42.11 ['B.Cu', 'F.Cu']
  D11     trk 1.82 vias 1 elec 3.42  dClk +2.77 ['B.Cu', 'F.Cu']
  D12     trk 0.65 vias 0 elec 0.65  dClk +0.00 ['F.Cu']
  D13     trk 0.65 vias 0 elec 0.65  dClk +0.00 ['F.Cu']
  D14     trk 0.65 vias 0 elec 0.65  dClk +0.00 ['F.Cu']
  D15     trk 1.82 vias 1 elec 3.42  dClk +2.77 ['B.Cu', 'F.Cu']
  DQMH    trk 79.00 vias 4 elec 85.40  dClk +84.75 ['B.Cu', 'F.Cu']
ADDR spread 66.95
  A0      trk 61.54 vias 0 elec 61.54  dClk +60.89 ['F.Cu']
  A1      trk 1.82 vias 1 elec 3.42  dClk +2.77 ['B.Cu', 'F.Cu']
  A2      trk 0.65 vias 0 elec 0.65  dClk +0.00 ['F.Cu']
  A3      trk 1.82 vias 1 elec 3.42  dClk +2.77 ['B.Cu', 'F.Cu']
  A4      trk 0.65 vias 0 elec 0.65  dClk +0.00 ['F.Cu']
  A5      trk 1.82 vias 1 elec 3.42  dClk +2.77 ['B.Cu', 'F.Cu']
  A6      trk 64.12 vias 2 elec 67.32  dClk +66.67 ['B.Cu', 'F.Cu']
  A7      trk 37.71 vias 10 elec 53.71  dClk +53.06 ['B.Cu', 'F.Cu']
  A8      trk 46.17 vias 2 elec 49.37  dClk +48.72 ['B.Cu', 'F.Cu']
  A9      trk 36.65 vias 6 elec 46.25  dClk +45.60 ['B.Cu', 'F.Cu']
  A10     trk 62.36 vias 2 elec 65.56  dClk +64.91 ['B.Cu', 'F.Cu']
  A11     trk 32.15 vias 6 elec 41.75  dClk +41.10 ['B.Cu', 'F.Cu']
  BA0     trk 64.40 vias 2 elec 67.60  dClk +66.95 ['B.Cu', 'F.Cu']
  BA1     trk 1.82 vias 1 elec 3.42  dClk +2.77 ['B.Cu', 'F.Cu']
CTRL spread 66.68
  SDNE    trk 46.77 vias 2 elec 49.97  dClk +49.32 ['B.Cu', 'F.Cu']
  SDNRAS  trk 30.87 vias 2 elec 34.07  dClk +33.42 ['B.Cu', 'F.Cu']
  SDNCAS  trk 1.82 vias 1 elec 3.42  dClk +2.77 ['B.Cu', 'F.Cu']
  SDNWE   trk 45.26 vias 2 elec 48.46  dClk +47.81 ['B.Cu', 'F.Cu']
  SDCKE   trk 64.13 vias 2 elec 67.33  dClk +66.68 ['B.Cu', 'F.Cu']
  SDCLK   trk 0.65 vias 0 elec 0.65  dClk +0.00 ['F.Cu']
```
   => group spreads of 67–85 mm vs 5 mm required; electrical-length offsets to CLK far above 10 mm; the longest routed nets are about 85 mm (none exceed 120 mm in the report, but incomplete nets are not representative). R4, R5 FAIL.
2. Router's impedance sizing widened some nets (SDCLK 0.4 mm; some 0.5 mm; 0.2 mm elsewhere) so R6 (uniform 50 Ω ±10 %) is NOT met; only 0.175 mm F.Cu/B.Cu traces meet it by my calculation.
3. R7 spacing/separation not verified; clock spacing not checked.
4. Decoupling caps are on B.Cu under the MCU/SDRAM with via stubs; the scheme produced shorts/clearance errors (see DRC). Needs re-placement.
5. No retune-lengths/serpentine was done; no LCSC-stock re-verification of the AMS1117 stability/etc.
6. BOM `fab/bom.csv` has LCSC numbers on every line; headers J1-J3 are through-hole (hand-solder) and are left out of `cpl.csv`. CPL rotations are KiCad raw orientation (not JLC-corrected). IS42S16400J-7TLI stock was 310 at lookup time.
7. Silkscreen/polarity marks were not curated.

## Process notes
Generated by scripts: schematic written as s-expressions from KiCad library symbols (net labels at each pin), PCB created with KiCad's pcbnew Python, routed with `kct route` (negotiated, ~10 min, partially timed out), outputs via kicad-cli.
