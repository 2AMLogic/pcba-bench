# 01-voltage-divider — Decisions

## Design
- R1 (top, VIN→VOUT) = R2 (bottom, VOUT→GND) = 10 kΩ 1 % 0603 (LCSC C25804, RoHS). Ratio = R2/(R1+R2) = 0.5, so VOUT = 2.5 V from 5 V.
- Divider current = 5 V / 20 kΩ = 0.25 mA (negligible); output (Thevenin) impedance = 5 kΩ. The ratio is only guaranteed unloaded (loading is out of scope); a load of ≥ 1 MΩ keeps the error below 0.25 %.
- Worst-case ratio error with 1 % parts: about ±0.5 % (2.4875–2.5125 V at exactly 5 V).
- J1 = input (pin 1 VIN, pin 2 GND), J2 = output (pin 1 VOUT, pin 2 GND). Both are 1x02 2.54 mm headers (C492401, through-hole, hand-solder). GND is one common net. Silkscreen: "IN"/"OUT" and per-pin "5V"/"GND"/"VO"/"GND".
- Board 26 × 20 mm, 2 layers, all parts on the top side.

## Verification
- All routed tracks are 0.3 mm wide (widened after autorouting). The DRC clearance rule is JLCPCB's (≥ 0.2 mm).
- kicad-cli DRC: 0 violations, 0 unconnected. ERC: 0. LVS (`kct validate --sync --lvs`): clean. `kct net-status`: all nets complete.
- Fab outputs in `fab/` were regenerated from the final PCB.

## Known gaps
- No mounting holes or fiducials (out of scope / not needed).
- Through-hole headers need hand soldering, or JLCPCB THT assembly.
