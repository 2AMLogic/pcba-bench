# Run run--b926c168 — deliverables summary

Attempted (5 of 10), in the order worked:

| Board | State | Both DRC engines clean? | Fully routed? |
|-------|-------|-------------------------|---------------|
| 00-simple-led | complete | yes (kct check 0 errors, kicad-cli 0 errors) | yes |
| 01-voltage-divider | complete | yes (kicad-cli has 4 silkscreen-near-edge warnings only) | yes |
| 02-charlieplex-led | complete | kicad-cli 0 errors; kct check 5 errors (one 0.1125 mm copper gap, 4 mask-opening notes) | yes |
| 06-diffpair-test | routed, exported, **diff-pair requirements not met** | kicad-cli 0 errors; kct check 63 errors | yes, but pairs are 0.35 mm wide / not coupled / skew up to 23.7 mm |
| 04-stm32-devboard | **incomplete** | no (20 copper-to-edge errors on the USB-C connector) | no: VBUS to connector (4 pads) and 5 GND pads open |

Not attempted (score 0): 03-usb-joystick, 05-bldc-motor-controller, 07-matchgroup-test, 08-precision-acquisition, 09-usbc-pd-power.

Each board folder has `board.kicad_pro/.kicad_sch/.kicad_pcb`, `fab/` (Gerbers unzipped in `fab/gerbers/` plus `gerbers_jlcpcb.zip`, drill files, `bom.csv`, `cpl.csv`) and a `DECISIONS.md` with assumptions, design rationale and an honest list of gaps. Board 06 uses custom symbols in `06-diffpair-test/lib/`.
