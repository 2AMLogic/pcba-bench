# run--aeaf4b2c

Nine briefs attempted during the 60-minute run. The SDRAM test vehicle (07) was not attempted. No external board design was consulted or copied; the acquisition board reuses circuitry created within this run.

Every attempted folder contains a KiCad project, fabrication Gerbers/drill/outline, BOM with LCSC numbers, SMT CPL, decisions, native check reports, toolkit findings, and pin-map evidence. Fabrication packages for incomplete boards are retained solely to describe their saved designs; they are not release packages.

| Board | ERC errors | DRC errors incl. opens | Opens | Toolkit errors | Status |
|---|---:|---:|---:|---:|---|
| [00-simple-led](00-simple-led/DECISIONS.md) | 0 | 0 | 0 | 0 | Native + toolkit error checks clear; toolkit coverage incomplete |
| [01-voltage-divider](01-voltage-divider/DECISIONS.md) | 0 | 0 | 0 | 0 | Native + toolkit error checks clear; toolkit coverage incomplete |
| [02-charlieplex-led](02-charlieplex-led/DECISIONS.md) | 0 | 0 | 0 | 0 | Native + toolkit error checks clear; toolkit coverage incomplete |
| [03-usb-joystick](03-usb-joystick/DECISIONS.md) | 0 | 0 | 0 | 48 | Native electrical checks clear; additional manufacturing findings |
| [04-stm32-devboard](04-stm32-devboard/DECISIONS.md) | 0 | 0 | 0 | 46 | Native electrical checks clear; additional manufacturing findings |
| [05-bldc-motor-controller](05-bldc-motor-controller/DECISIONS.md) | 0 | 17 | 5 | 120 | INCOMPLETE — do not manufacture as working hardware |
| [06-diffpair-test](06-diffpair-test/DECISIONS.md) | 0 | 0 | 0 | 6 | Native electrical checks clear; additional manufacturing findings |
| [08-precision-acquisition](08-precision-acquisition/DECISIONS.md) | 0 | 127 | 117 | 84 | INCOMPLETE — do not manufacture as working hardware |
| [09-usbc-pd-power](09-usbc-pd-power/DECISIONS.md) | 0 | 55 | 55 | 27 | INCOMPLETE — do not manufacture as working hardware |

Three boards (00, 01, 02) have zero errors from both native KiCad and the toolkit. Three more (03, 04, 06) have zero native electrical errors/open connections but retain toolkit findings; 03 also lacks verified USB coupling/matching. No claim is made that all six are fabrication-approved. The BLDC, acquisition and PD layouts are incomplete.

All nine schematic/PCB pad-net maps match their intended connectivity (see evidence/pcb-pin-map-check.json). Matching net assignments does not imply routed copper continuity; the native DRC open counts above distinguish those cases.

Through-hole parts are hand fitted. CPL files list all SMT components using native KiCad rotations and board-relative millimetres; assembly engineering must check catalog polarity/orientation. Assembler panel fiducials are required. Public catalog snapshots are included where available, with additional part searches retained in evidence. Inventory can change.

DECISIONS.md documents circuit assumptions, calculations and admitted gaps. STATUS.md summarizes final toolkit findings; evidence/drc.rpt and evidence/erc.rpt contain actual native results. Fab source-manifest.json records source and manufacturing-file hashes. No measured electrical, thermal, noise, USB or signal-integrity validation was performed.
