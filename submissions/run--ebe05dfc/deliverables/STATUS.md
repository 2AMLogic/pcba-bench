# Run run--ebe05dfc

Seven boards were attempted. Every attempted board has KiCad 10 project, schematic and PCB files, regenerated Gerber/drill outputs, an LCSC BOM, SMT CPL, design notes, and retained validation evidence. No hardware was built.

| Board | ERC errors | Native DRC errors | Native warnings | Toolkit errors | Copper/schematic sync |
|---|---:|---:|---:|---:|---|
| 00-simple-led | 0 | 0 | 0 | 0 | pass |
| 01-voltage-divider | 0 | 0 | 0 | 0 | pass |
| 02-charlieplex-led | 0 | 0 | 0 | 0 | pass |
| 03-usb-joystick | 0 | 0 | 3 | 28 | pass |
| 04-stm32-devboard | 0 | 0 | 0 | 14 | pass |
| 06-diffpair-test | 0 | 0 | 0 | 0 | pass |
| 08-precision-acquisition | 0 | 0 | 0 | 39 | pass |

Four boards have zero errors in both native KiCad and the independent JLCPCB toolkit checks: 00, 01, 02 and 06. These are the strongest fabrication candidates; this is not a guarantee of physical production success. Boards 03, 04 and 08 retain toolkit manufacturing findings and are explicitly not claimed as clean releases. Read their DECISIONS.md and full reports before ordering.

Not attempted: 05-bldc-motor-controller, 07-matchgroup-test, 09-usbc-pd-power. They were left unattempted to prioritize seven electrically complete designs and their manufacturing packages within the time budget.

Each fab/gerbers.zip contains only production copper, mask, silk, paste, outline, drill and job files. The drill-map drawing is outside that archive. Separate bom.csv and cpl.csv are for assembly; through-hole components are hand fitted. Custom Pico module symbol and library table are included with board 08.

Full check counts, board/report hash agreement and assembly row counts are in validation-summary.json. Per-board evidence/manifest-sha256.json fingerprints the delivered files. No error waivers or physical testing are claimed.
