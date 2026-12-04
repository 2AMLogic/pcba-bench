# 04-stm32-devboard — Decisions

## Assumptions
- MCU: STM32F103C8T6, LQFP-48 (LCSC C8734). USB data lines are NOT used (optional per brief); the USB-C connector is power-only. D+/D-/SBU pins are left unconnected (no-connect markers).
- Power connector: USB-C 16-pin receptacle (HRO TYPE-C-31-M-12, LCSC C165948) with 5.1 kΩ pull-downs on CC1 and CC2 (R1, R2, LCSC C23186) so a C-to-C cable / PD source supplies 5 V VBUS.
- Board: 50 mm x 35 mm, 2 layers; all SMT parts on top; SWD and USB-C at the board edges.

## Power
- U2 AMS1117-3.3 (SOT-223, LCSC C6186): 3.3 V ±2 %, 1 A capable, dropout 1.1–1.3 V. At the 4.5 V USB minimum the headroom is 1.2 V, at the edge of its dropout at high current, but fine at the ≤300 mA MCU load (dropout ≈ 1.0 V at 300 mA).
- Thermal: worst case (5.5 V − 3.3 V) x 0.3 A = 0.66 W. SOT-223 on a 2-layer board with the tab tied into the GND pour gives roughly 50–60 °C/W, so ≈ +35–40 °C rise, junction ≈ 65 °C at 25 °C ambient, inside the 125 °C limit.
- C1 (10 µF, input) and C2 (10 µF, output) 0805 X5R (LCSC C15850) at the LDO; ripple on a linear regulator from a USB source is well under 100 mV p-p.
- Decoupling: 100 nF (C14663) on each of the three VDD pins (C3–C5), VDDA (C6) and VBAT (C7); VDDA additionally has 1 µF (C8, LCSC C15849) and is fed through a 0 Ω jumper FB1 (LCSC C21189, footprint allows substituting a ferrite bead). VBAT is tied to 3.3 V through R7 (0 Ω). 10 µF bulk on the 3.3 V rail (C2).

## Clock, reset, boot
- Y1: 8 MHz crystal, 3225 4-pad, CL = 12 pF (LCSC C403948) on OSC_IN/OSC_OUT (PD0/PD1), with C9/C10 = 15 pF C0G (LCSC C1644): CL ≈ 15/2 + ~4 pF stray ≈ 11.5 pF. PLL to 72 MHz is possible from 8 MHz.
- NRST: 10 kΩ pull-up (R3, LCSC C25804), 100 nF to GND (C11), tactile reset button SW1 (6x6 SMD, LCSC C7470159), and NRST is on the SWD header.
- BOOT0: 10 kΩ to GND (R4) → boots from main flash. BOOT1 (PB2) is left floating; it is ignored when BOOT0 = 0.

## Debug / LED
- J2: 1x6 2.54 mm header (LCSC C37208) at the right edge: 1 = 3V3 (target voltage), 2 = SWDIO (PA13), 3 = SWCLK (PA14), 4 = SWO (PB3), 5 = NRST, 6 = GND.
- D1 red 0603 LED (LCSC C2286) from PC13 through R5 = 1 kΩ (LCSC C21190): I ≈ (3.3 − 2.0)/1 k ≈ 1.3 mA, within PC13's 3 mA sink limit.

## Layout
- Autorouted with 0.2 mm traces and 0.15 mm clearance (board minimums 0.15 / 0.15); GND pours on both layers.
- Crystal is placed directly beside the OSC pins.

## Known gaps
- Through-hole parts: none (the USB-C receptacle has SMT signal pads plus through-hole shell anchors, standard for JLCPCB assembly). The SWD header is through-hole and hand-soldered.
- Part availability checked against kct's offline LCSC catalog only.
- Verification results: see the end of this file (appended after the final run).

## Verification results (final run) — THIS BOARD IS INCOMPLETE
Net naming note: the 3.3 V rail is named `V33` and the USB 5 V input `VIN5` in both schematic and PCB (renamed from +3V3/VBUS during layout because the autorouter classifies `+`/VBUS names as pour-only nets and refused to route them as traces).

- `kct erc`: pass (0 errors). `kct validate --sync --lvs`: clean (schematic and PCB footprints/nets match).
- Routing: 50 of 52 nets fully connected (all MCU signals, crystal, SWD, reset, boot, LED, CC pull-downs, V33 via a bottom-side 3.3 V pour plus stitching vias, GND via top/bottom pours plus stitching vias). **Still unconnected:**
  - `VIN5` (5 V): the four USB-C VBUS pads J1.A4/A9/B4/B9 are not connected to C1/U2. The autorouter reported "no path" for every attempt (the connector's SMT pads sit ~0.5 mm from the left board edge, inside the edge-clearance keep-out). Moving the connector 1.5 mm inboard was tried and reverted because dragging the CC traces created shorts.
  - `GND`: 5 pads (U1 pins 8/23/35/47 and C5.2) have no via to the ground pours; `kct stitch` could not place vias next to the LQFP pads.
- `kicad-cli pcb drc --refill-zones`: 20 errors (all copper-to-edge clearance on the USB-C connector pads/anchors at the left edge) + 6 unconnected items (the opens above).
- `kct check --mfr jlcpcb`: 29 errors (16 pad-edge clearance, 4 trace-edge clearance, 2 hole-edge clearance on J1; 6 "single pad net" notes for the intentionally unused USB D+/D-/SBU pads; 1 connectivity).
- Export: produced with `--skip-drc-floor`; `fab/` contains Gerbers, drills, `bom.csv` (LCSC on every line) and `cpl.csv`, but **the board is not manufacturable as-is**.

### What is needed to finish
1. Move J1 about 1.5 mm inboard (or shrink the edge keep-out for the connector) and re-route CC1/CC2 and VIN5 (VBUS pads → C1 → U2.VI), ~15 minutes of manual routing.
2. Add four GND vias beside U1 pins 8/23/35/47 and one at C5.2 (short 0.2 mm stubs to vias into the bottom GND pour).
3. Re-run both DRC engines and re-export.

Late note: one hand-added 0.2 mm GND stub plus 0.5/0.3 mm via next to U1 pin 23 (sheet 155.75, 111.66 → 113.06) remains in the file; it passes DRC (kicad-cli reports it only as a dangling-track warning) but did not reduce the open count. A second trial via that crossed the VBAT trace was removed. Final kicad-cli result: 20 copper-edge errors, 6 unconnected items, 1 dangling-track warning.
Last attempt (not adopted): a hand-drawn VBUS link from J1.A4 to C1.1 was trialled on a copy. On F.Cu it crosses the CC2 trace; dropped to B.Cu with a via it collides with the USB-C NPTH alignment hole (hole clearance 0.25 mm). This confirms the fix must start with moving J1 inboard and re-routing CC1/CC2. The delivered PCB is unchanged by these trials.
