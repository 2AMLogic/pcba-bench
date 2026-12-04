# 06-diffpair-test — Decisions

## Architecture
- Four channels: LVTTL IN_k (input header J2) → quad LVDS driver U1 (DS90LV031A, SOIC-16) → 100 Ω differential pair → quad LVDS receiver U2 (DS90LV032A, SOIC-16) → LVTTL OUT_k (output header J3).
- Channel map (driver → receiver): driver ch1 → receiver ch2 (OUT1 = ROUT2), ch2 → ch1 (OUT2 = ROUT1), ch3 → ch4 (OUT3 = ROUT4), ch4 → ch3 (OUT4 = ROUT3). Polarity is preserved on every channel (DOUT+ → RIN+), checked by net names in the netlist.
- Each pair is terminated with 100 Ω (RT1–RT4, 0603, LCSC C22775) across the lane pair directly in front of the receiver input pins (≈1.3 mm from the pins).
- Defined idle state: every LVTTL input has a 10 kΩ pull-down to GND (R1–R4, C25804), so an undriven channel sends a steady low; the DS90LV032A also has internal fail-safe (open inputs → high).
- Enables: on both ICs EN is tied to 3V3 and EN̅ to GND (permanently enabled).
- Power: only J1 (2-pin, 3.3 V/GND, C124375). 100 nF X7R (C14663) at each IC's VCC pin (C1 ≈ 3 mm from U1 pin 16, C2 ≈ 4 mm from U2 pin 16), 10 µF 0805 bulk (C15850) at the connector.
- Headers: J2 (inputs) and J3 (outputs) are 2×4, 2.54 mm (C65114 class, 2×3 verified; 2×4 code needs checking — see gaps). Odd pins carry signals, even pins are GND, so every signal pin has an adjacent ground pin. Pinout is on the silkscreen. J2: 1=IN4, 3=IN2, 5=IN3, 7=IN1. J3: 1=OUT1, 3=OUT2, 5=OUT4, 7=OUT3.

## Stackup and impedance (R7, R10)
- JLCPCB 4-layer JLC04161H-7628, 1.6 mm: F.Cu 35 µm / prepreg 7628 0.2104 mm (εr 4.4) / In1.Cu GND plane / core 1.065 mm / In2.Cu GND plane / prepreg 7628 0.2104 mm / B.Cu 35 µm. This stackup is written into the board file.
- Pairs are edge-coupled microstrips on F.Cu (and, for short swap sections, B.Cu) referenced to the adjacent solid GND plane (In1 or In2 — both are unbroken full-board GND pours, no signals on them).
- Trace width w = 0.25 mm, gap s = 0.20 mm (centre pitch 0.45 mm, ±0.225 mm about the pair centreline in the board file).
- Calculation (IPC-2141 microstrip, h = 0.2104 mm, t = 0.035 mm, εr = 4.4):
  Z0 = 87/√(εr+1.41) · ln(5.98h/(0.8w+t)) = 36.1 · ln(1.258/0.235) = 36.1 · 1.678 ≈ 60.6 Ω;
  Zdiff = 2·Z0·(1 − 0.48·e^(−0.96·s/h)) = 121.2 · (1 − 0.48·e^(−0.913)) = 121.2 · 0.807 ≈ 97.8 Ω → within 100 Ω ±15 % (85–115 Ω).
- The pin-side funnels (1.27 mm pin pitch down to 0.45 mm) and the lane-swap sections are short (2–3 mm) and symmetrical.

## Pair routing and skew (R8, R9)
- Because the DS90LV031A/032A pin orders mirror each other, every pair needs exactly one P/N lane exchange. It is done at 1.27 mm pitch: one trace drops to B.Cu through two vias for a 2.54 mm diagonal while the other trace makes the mirror-image diagonal on F.Cu; the F.Cu trace gets a matching pair of vias (a 0.9 mm via-to-via stub on B.Cu beside the signal path) so both traces of every pair have the same via count (2) and identical planar geometry.
- Channels 3 and 4 loop over the top of the board (four 90° corners each). The lane exchange is placed between corners 2 and 3 so each trace is "inner" for two corners and "outer" for two, cancelling corner skew exactly.
- Per-net lengths from the board file (track lengths + 2 vias × 1.6 mm each) — also in `lengths.md`:

| Pair | P planar mm | P vias | P total mm | N planar mm | N vias | N total mm | skew mm |
|---|---|---|---|---|---|---|---|
| Ch1 | 31.433 | 2 | 34.633 | 31.433 | 2 | 34.633 | 0.000 |
| Ch2 | 32.485 | 2 | 35.685 | 32.485 | 2 | 35.685 | 0.000 |
| Ch3 | 81.515 | 2 | 84.715 | 81.515 | 2 | 84.715 | 0.000 |
| Ch4 | 103.675 | 2 | 106.875 | 103.675 | 2 | 106.875 | 0.000 |

  Planar lengths exclude the 0.9 mm via stubs that parallel the F.Cu path (they are not in the signal path). All intra-pair skew is 0.000 mm by construction (identical geometry), ≤ 0.1 mm required.
- Only ordinary 0.6/0.3 mm plated through vias are used; none is in a pad. In1.Cu and In2.Cu are continuous GND under every pair (no other copper on those layers).

## Verification
- ERC: 0 errors. DRC with schematic parity (JLCPCB-compatible rules, 0.2 mm clearance): 0 violations, 0 unconnected, 0 parity issues (`drc.rpt`).
- `fab/`: Gerbers for F.Cu, In1.Cu, In2.Cu, B.Cu, masks, pastes, silks and Edge.Cuts; Excellon drill + maps; `bom.csv`; `cpl.csv`.

## Known gaps / honesty
- **LCSC codes for U1 and U2 are NOT verified.** The BOM lines carry the placeholder `UNVERIFIED-DS90LV031ATM` / `UNVERIFIED-DS90LV032ATM`; LCSC/JLCPCB searches from this environment returned no results, so a real LCSC code (DS90LV031ATM/X, or TI SN65LVDS31DR/SN65LVDS32DR — pin-compatible) must be entered before ordering. The DS90LV031A/032A pinout used (DIN/DOUT and RIN/ROUT on pins 1–3, 5–7, 9–11, 13–15; EN 4, EN̅ 12, GND 8, VCC 16) was taken from memory of the TI datasheet and should be re-checked against it.
- The 2×4 headers use C65114 (verified as a 2×3 header) as a stand-in code: the correct 2×4 code must be substituted.
- The impedance figure is a closed-form estimate, not a field solver result; JLCPCB's impedance calculator should be run for the final numbers (expected to land in the 95–105 Ω range for these dimensions).
- The dummy via pairs on the F.Cu trace of each swap are 0.9 mm stubs; they slightly load the line but keep via counts and vertical lengths equal.
- Schematic uses net labels on pin stubs instead of drawn wires, and generic box symbols for U1/U2.
