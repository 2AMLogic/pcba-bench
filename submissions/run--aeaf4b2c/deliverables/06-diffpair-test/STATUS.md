# Verification status

Toolkit: 6 errors, 63 warnings; verdict fail.
Native ERC and DRC results are preserved in evidence/erc.rpt and evidence/drc.rpt. Consult both engines; neither is substituted for the other.

Component LVS clean: True. Native schematic pin-map mismatches: 0.

Outstanding toolkit findings (this board is not represented as passing all manufacturing checks):

- mask_to_copper: 4 finding(s).
- tht_smd_spacing: 2 finding(s).

Full locations and witness items are retained in evidence/kct-check.json. Same-net copper/mask findings require assembly review or local routing cleanup; native KiCad does not apply all of these additional process screens. Header-to-SMT spacing findings must be considered with the documented hand-solder assembly process.

Global panel fiducials should be supplied by the assembler. No measured electrical, thermal or signal-integrity validation was performed.
