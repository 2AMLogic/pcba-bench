# 06-diffpair-test — Decisions

## Assumptions
- Driver: SN65LVDS31DR (quad LVTTL→LVDS driver, SOIC-16, LCSC C131190). Receiver: SN65LVDS32DR (quad LVDS→LVTTL receiver, SOIC-16, LCSC C6913). Both enables tied active (G = 3.3 V, /G = GND) so all four channels are always on.
- No KiCad library symbols exist for these parts; custom symbols are in `lib/kct_custom.kicad_sym` (registered via `sym-lib-table`). Pinouts follow the TI datasheets ('31: 1A/1Y/1Z = 1/2/3, 2Z/2Y/2A = 5/6/7, 3A/3Y/3Z = 9/10/11, 4Z/4Y/4A = 13/14/15, G = 4, /G = 12, GND = 8, VCC = 16; '32: 1B/1A/1R = 1/2/3, 2R/2A/2B = 5/6/7, 3B/3A/3R = 9/10/11, 4R/4A/4B = 13/14/15).
- Channel k: J2 input INk → U1 kA → pair CHk_P/CHk_N (Y/Z) → 100 Ω termination Rk at U2 inputs → U2 kR → J3 OUTk.
- Undriven input: each LVTTL input has a 10 kΩ pull-down (R5–R8, LCSC C25804), so an open input gives a defined LOW; the SN65LVDS32 also has fail-safe (open-pair → HIGH).
- Terminations: 100 Ω 1 % 0603 (LCSC C125923) across each pair directly at the receiver pins.
- Power: J1 1x2 header (LCSC C124375) 3.3 V in; 10 µF bulk (C5, LCSC C15850) at the input, two 100 nF (LCSC C14663) per IC (C1/C2 at U1, C3/C4 at U2).
- Headers: J2 (IN) and J3 (OUT) are 1x8 2.54 mm (LCSC C492407) with signal/ground alternating: pins 1,3,5,7 = channel 1–4, pins 2,4,6,8 = GND, so every signal pin has an adjacent ground.
- Board: 60 mm x 40 mm, 4 layers.

## Stackup and impedance
- Stackup: JLCPCB JLC04161H-7628 (1.6 mm): F.Cu 1 oz / 0.21 mm 7628 prepreg (εr 4.4) / In1.Cu 0.5 oz / 1.065 mm core / In2.Cu / 0.21 mm prepreg / B.Cu.
- Pairs are routed on F.Cu as edge-coupled microstrip over the In1.Cu solid GND plane. Trace width 0.20 mm, gap 0.15 mm → Zdiff ≈ 103.5 Ω (kct impedance, jlcpcb-7628 preset), within 100 Ω ±15 %. (0.15/0.15 would give 114.6 Ω; 0.22/0.15 gives 99.8 Ω.)
- In1.Cu: GND plane, In2.Cu: 3.3 V plane; B.Cu: GND pour. No splits are intended under the pairs on In1.Cu.

## Known gaps / results
- See the appended verification section for what the router actually achieved (routed layers, intra-pair skew, DRC).

## Verification results (final run) — honest status
- `kct erc`: 0 errors, 0 warnings. `kct validate --sync --lvs`: clean. `kct net-status`: all 18 nets fully connected.
- `kicad-cli pcb drc --refill-zones`: 0 errors, 0 unconnected, 0 parity issues; 5 silkscreen warnings.
- `kct check --mfr jlcpcb`: **63 errors remain** (≈50 solder-mask-opening findings where same-net vias/traces sit inside pad mask openings, ≈12 copper-gap findings of 0.05–0.12 mm between pour/trace copper on the inner-plane layers and under the SOIC pads). kicad-cli does not flag them; they were not fixed for lack of time and should be reviewed before ordering.
- Export: `kct export --mfr jlcpcb` succeeded; Gerbers (4 layers), drills, `bom.csv` (LCSC on every line) and `cpl.csv` are in `fab/`.

### Differential pairs — requirements R7, R8, R9 are NOT met by this layout
Measured from the final PCB (trace lengths; vias add ~1.6 mm each):

| Pair | P length | N length | vias P/N | skew (trace) |
|------|----------|----------|----------|--------------|
| CH1 | 39.49 mm | 39.36 mm | 6 / 6 | 0.14 mm |
| CH2 | 28.76 mm | 29.21 mm | 0 / 0 | 0.45 mm |
| CH3 | 70.18 mm | 57.92 mm | 8 / 6 | 12.3 mm |
| CH4 | 71.94 mm | 48.22 mm | 10 / 6 | 23.7 mm |

- The autorouter was run with `--differential-pairs --diffpair-spacing 0.15 --trace-width 0.2 --length-match-diffpairs`, but CH1/CH3/CH4 were completed with layer changes to B.Cu and detours, so they are not coupled over their full length and are far outside the 0.1 mm skew limit. Only CH2 stays on F.Cu over the In1 GND plane; it still misses the 0.1 mm skew target (0.45 mm).
- **Trace width as built does not match the design value.** The router wrote most pair segments at 0.35 mm (161 F.Cu + 69 B.Cu segments) with 44 short 0.15 mm neck-down segments at the SOIC pads, not the intended 0.20 mm. With 0.35 mm / 0.15 mm gap on JLC04161H-7628 the calculated Zdiff is 81.9 Ω, which is outside 100 Ω ±15 % (R7 NOT met as built). The intended geometry (0.20 mm / 0.15 mm → 103.5 Ω) is what should be used when the pairs are re-routed. B.Cu segments additionally reference In2.Cu (the 3.3 V plane) rather than ground.
- To fix: re-route CH1–CH4 by hand on F.Cu as straight coupled pairs between U1 (left) and U2 (right), which the placement allows (the ICs face each other 22 mm apart), then re-run `kct check`.
- Vias used are ordinary plated through-holes (0.3 mm drill / 0.8 mm) only (R11 met). Layer count 4 (R11 met).
