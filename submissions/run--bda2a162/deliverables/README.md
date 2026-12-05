# Run run--bda2a162 — deliverables status

| Board | Layers | ERC | DRC violations | Unconnected | Status |
|---|---|---|---|---|---|
| 00-simple-led | 2 | 0 | 0 | 0 | complete |
| 01-voltage-divider | 2 | 0 | 0 | 0 | complete |
| 02-charlieplex-led | 2 | 0 | 0 | 0 | complete |
| 03-usb-joystick | 2 | 0 | 0 | 13 | partial: schematic complete, layout not fully routed (see its DECISIONS.md) |
| 04-stm32-devboard | 2 | 0 | 0 | 0 | complete |
| 05-bldc-motor-controller | – | – | – | – | not attempted |
| 06-diffpair-test | 4 | 0 | 0 | 0 | complete |
| 07-matchgroup-test | – | – | – | – | not attempted |
| 08-precision-acquisition | – | – | – | – | not attempted |
| 09-usbc-pd-power | – | – | – | – | not attempted |

Each attempted folder contains `board.kicad_pro/.kicad_sch/.kicad_pcb`, `fab/` (Gerbers, Excellon drill + maps, `bom.csv`, `cpl.csv`), `drc.rpt`/`drc.json`, `erc.json`, `netlist.net` and `DECISIONS.md`.
All boards were generated from the scripts in `../tools/` (`kgen.py` + one `bNN.py` per board) and verified with `kicad-cli` 10.0.8 (ERC, DRC with schematic parity and zone refill).
Known unverified LCSC codes are listed in the DECISIONS.md of boards 03 and 06.
