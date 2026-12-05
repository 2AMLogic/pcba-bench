# run--ca689a46

Nine boards have complete routed connectivity and zero reported ERC errors/warnings, DRC violations, unconnected pads, and schematic/PCB footprint-parity errors. Board07 is an incomplete attempt and must not be fabricated as a functional assembly. No hardware has been built or measured; electrical and thermal estimates are documented individually.

Each board directory contains the KiCad10 project, fabrication Gerbers/drills, LCSC-coded BOM, top-side CPL and DECISIONS.md. Through-hole parts are in the BOM and hand-assembled. Acquisition module sockets/headers are documented stacked hardware. CPL coordinates use the lower-left plot origin, millimeters, positiveYup.

| Board | Final status |
|---|---|
|00-simple-led|Complete; ERC/DRC/connectivity clean|
|01-voltage-divider|Complete; ERC/DRC/connectivity clean|
|02-charlieplex-led|Complete; ERC/DRC/connectivity clean|
|03-usb-joystick|Complete; ERC/DRC/connectivity clean; firmware out of scope|
|04-stm32-devboard|Complete; ERC/DRC/connectivity clean|
|05-bldc-motor-controller|Complete; ERC/DRC/connectivity clean; firmware out of scope|
|06-diffpair-test|Complete; ERC/DRC/connectivity clean; analytical impedance estimate|
|07-matchgroup-test|INCOMPLETE: unresolved routes, matching/spacing/impedance gaps; do not fabricate|
|08-precision-acquisition|Complete; ERC/DRC/connectivity clean; firmware and calibration required|
|09-usbc-pd-power|Complete; ERC/DRC/connectivity clean; standalone factory PD profiles|

See evidence/erc.rpt and drc.rpt for verbatim checks; connectivity.json independently compares schematic and PCB node sets. assembly-check.json compares CPL placements to board footprints. stats.json, top.png, top.svg and schematic.pdf aid review. sha256.json identifies delivered design and fabrication data. A clean rule check is not a measured electrical or regulatory certification. Live sourcing/feeder availability is not guaranteed.

Timer started before file inspection; source work was limited to supplied briefs/requirements/fab constraints, installed KiCad libraries, and public component datasheets/catalogs. All layouts were generated during this run.
