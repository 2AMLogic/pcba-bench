# 00-simple-led — design decisions

## Circuit
J1 pin 1 = +5V, pin 2 = GND. +5V -> R1 (330 Ω, 0603, 1 %) -> D1 (red 0603 LED, Hongmei KT-0603R) -> GND. No regulator.
- I = (5.0 V − 2.0 V) / 330 Ω = **9.1 mA** (slightly below the 10 mA target, as the brief allows). The KT-0603R is rated for 20 mA continuous, so 9.1 mA is well within that. R1 dissipates 27 mW, against a 100 mW rating.

## Board
- 22 × 17 mm, 2 layers, 1.6 mm FR-4. All parts are on the top side. J1 is a through-hole 1×2 2.54 mm male header (C124375), hand-soldered or THT-assembled.
- The front silkscreen labels the J1 pins "+5V" and "GND". The footprint also has its standard square pin-1 pad.
- Default 0.25 mm tracks with 0.2 mm clearance, plus a GND pour on B.Cu. Vias are 0.6/0.3 mm.

## Process
I generated the schematic and PCB with a Python script (`scripts/b00.py`, using the KiCad pcbnew API and a simple grid router I wrote). The schematic uses net labels on every pin rather than drawn wires.
- kicad-cli DRC with schematic parity: 0 errors, 0 unconnected items, 0 parity issues. Remaining warnings are cosmetic: footprint silkscreen is clipped by solder mask.
- kicad-cli ERC: 0 errors.

## BOM / LCSC
I checked each LCSC number against the JLCPCB parts API on the day of the run, and all were in stock: C23138 (330 Ω 0603), C2286 (KT-0603R), C124375 (1×2 header).

## Known gaps / caveats
- `cpl.csv` comes from the KiCad position export, which uses KiCad's Y-up coordinates, so Y values are negative. Rotations have **not** been corrected for JLCPCB's per-part rotation offsets. Check the LED polarity in JLC's placement preview before ordering.
- There are no mounting holes (out of scope).
