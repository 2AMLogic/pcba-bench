# Verification status

Toolkit: 120 errors, 133 warnings; verdict fail.
Native ERC and DRC results are preserved in evidence/erc.rpt and evidence/drc.rpt. Consult both engines; neither is substituted for the other.

Component LVS clean: True. Native schematic pin-map mismatches: 0.

Outstanding toolkit findings (this board is not represented as passing all manufacturing checks):

- ampacity: 51 finding(s).
- clearance_segment_segment: 4 finding(s).
- clearance_pad_segment: 4 finding(s).
- clearance_segment_via: 1 finding(s).
- physical_copper_gap: 4 finding(s).
- connectivity: 5 finding(s).
- silk_pad_clearance: 2 finding(s).
- mask_to_copper: 49 finding(s).

Full locations and witness items are retained in evidence/kct-check.json. Same-net copper/mask findings require assembly review or local routing cleanup; native KiCad does not apply all of these additional process screens. Header-to-SMT spacing findings must be considered with the documented hand-solder assembly process.

Global panel fiducials should be supplied by the assembler. No measured electrical, thermal or signal-integrity validation was performed.
