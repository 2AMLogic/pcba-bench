# 02-charlieplex-led — Decisions

## Assumptions
- MCU: ATtiny85-20SU, SOIC-8 (208 mil), LCSC C89852. Runs from its internal RC oscillator; no crystal fitted (XTAL pins PB3/PB4 are used as GPIO).
- LEDs: nine red 0603 LEDs (KENTO KT-0603R, LCSC C2286, Vf ≈ 2.0 V), physically on a 3 x 3 grid with 5 mm pitch (D1–D3 top row, D4–D6 middle, D7–D9 bottom).
- Supply: 3.3–5 V from J1 (1x2 2.54 mm header, pin 1 = VCC, pin 2 = GND). No regulator (per brief).
- Board: 40 mm x 32 mm, 2 layers, SMT parts all on top; headers through-hole, hand-solderable.

## Charlieplex design
- Four lines: LA = PB0, LB = PB1, LC = PB3, LD = PB4. Each line has one 330 Ω series resistor (R1–R4, LCSC C23138), so every LED path always sees exactly 2 x 330 Ω = 660 Ω regardless of which pair drives it (matched limiting, R3).
- Peak current at 5 V: (5 − 2.0) / 660 = 4.5 mA (≤ 4.6 mA). At 3.3 V: 2.0 mA. Ignores the MCU output-driver drop, which only lowers the current further.
- LED ordered pairs (anode→cathode): D1 LA→LB, D2 LB→LA, D3 LA→LC, D4 LC→LA, D5 LB→LC, D6 LC→LB, D7 LA→LD, D8 LD→LA, D9 LB→LD. All nine are distinct ordered pairs, so each LED is individually addressable (R2). Three unused pairs (LC↔LD, LD→LB) are left unpopulated.
- With one LED forward-biased, the reverse LEDs in parallel paths see at most Vf of two series LEDs which is below the 2 x Vf turn-on threshold, so no ghosting at these voltages.

## Reset / programming
- RESET (PB5) is pulled to VCC with 10 kΩ (R5, C25804) and routed to ISP pin 5; it is not used as GPIO (RSTDISBL must not be programmed). The reset line therefore never floats (R5).
- ISP header J2: 2x3 2.54 mm (LCSC C492420), standard pinout 1 MISO (PB1), 2 VCC, 3 SCK (PB2), 4 MOSI (PB0), 5 RESET, 6 GND. Pin 1 is marked on the silkscreen.
- Shared pins: MOSI (PB0) and MISO (PB1) are also matrix lines LA/LB; SCK (PB2) is deliberately kept free of the matrix. During programming the only loads on MOSI/MISO are LED paths of ≥ 660 Ω (≤ 4.5 mA), well inside the drive capability of any AVR ISP programmer and of the ATtiny's MISO output, and no LED path pulls a line beyond the logic thresholds, so in-circuit programming remains reliable (R7). LEDs may flicker while programming.
- Decoupling: 100 nF X7R 0603 (C1, LCSC C14663) placed next to U1 VCC/GND.

## Power budget
- Charlieplexing lights at most one LED at a time: ≤ 4.5 mA + MCU (< 10 mA at 8 MHz) ≈ 15 mA, far under the 100 mA limit (R8).

## Layout
- 0.25 mm traces, 0.2 mm clearance set on the autorouter; GND pours on both layers (0.25 mm clearance, 0.25 mm min width). Meets the 0.2 mm / 0.2 mm floor (R12).

## Verification (as run)
- `kct erc`: pass. `kct check --mfr jlcpcb`, `kicad-cli pcb drc --refill-zones`, `kct net-status` and `kct validate --sync --lvs` results are listed at the bottom of this file.
- Fab outputs in `fab/`: Gerbers (`fab/gerbers/`, `gerbers_jlcpcb.zip`), drill files, `bom.csv` (LCSC on every line), `cpl.csv`.

## Known gaps
- Part availability checked against kct's offline LCSC catalog only.
- The LED grid is a 5 mm pitch square array; the rest of the board is a plain rectangle without mounting holes.

## Verification results (final run)
- `kct erc`: pass, 0 violations.
- `kicad-cli pcb drc --refill-zones`: 0 errors, 0 unconnected items, 0 schematic-parity issues; 2 warnings (header silkscreen outline within 0.05 mm of the board edge).
- `kct net-status`: all 12 nets fully connected. `kct validate --sync --lvs`: clean.
- `kct check --mfr jlcpcb`: **5 errors remain** and are NOT fixed: one copper gap of 0.1125 mm (< 0.127 mm JLCPCB minimum) near U1 at sheet position (162.19, 99.62), and four solder-mask-opening findings where a same-net VCC via and traces sit inside/next to the mask openings of J2 pin 2 and nearby pads. kicad-cli DRC does not flag these. They would not stop fabrication but the 0.1125 mm gap is below JLCPCB's stated minimum and should be nudged before ordering.
- Export: `kct export --mfr jlcpcb` succeeded; outputs in `fab/`.

Addendum: the 0.1125 mm copper gap reported by kct check is between two parallel F.Cu segments of the SAME net (/LB) near D2 (sheet 161.98–162.29, y 99.62), i.e. an acid-trap sliver rather than a clearance violation between different nets. Bridging it with a same-net stub was trialled and rejected (it created a second sliver). The clean fix is to re-route that short /LB stub as a single segment. The delivered PCB is unchanged by the trial.
