# 00-simple-led — Decisions

## Design
- J1: 1x02 2.54 mm pin header (LCSC C492401, THT, hand-solder OK). Pin 1 = +5V, pin 2 = GND; silkscreen "+5V"/"GND" next to the pins, plus the footprint's pin-1 square pad.
- R1: 330 Ω 0603 (C23138) in series with D1: red 0603 LED (C2286, Vf ≈ 2.0 V, 20 mA continuous max).
- LED current: I = (5 V − 2.0 V) / 330 Ω ≈ 9.1 mA (slightly below the 10 mA target, well within the 20 mA rating). R1 dissipation ≈ 27 mW (0603 rating 100 mW).
- No regulator; the 5 V input drives the R1–D1 path directly.
- Board 22 × 16 mm, 2 layers, all parts on the top side.

## Verification (run on the final files)
- KiCad ERC: 0 errors, 0 warnings. KiCad DRC (kicad-cli, JLCPCB rule file): 0 violations, 0 unconnected.
- `kct net-status`: all nets complete. `kct validate --sync --lvs`: LVS clean.
- Fab outputs in `fab/` regenerated from the final PCB by `kct export --mfr jlcpcb` (Gerbers in `fab/gerbers/`, `bom.csv`, `cpl.csv`).

## Known gaps
- No mounting holes and no fiducials (not required; JLCPCB can add panel fiducials).
- LED Vf taken as the typical value from the part class; actual current varies about ±1 mA with the LED's Vf spread.
- CPL coordinates come from the kct exporter (KiCad page origin, Y negated); check the rotation and offset in JLCPCB's preview before ordering.
