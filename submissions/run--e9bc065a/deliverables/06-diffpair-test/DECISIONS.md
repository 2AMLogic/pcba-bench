# 06-diffpair-test — design decisions

## Circuit (×4 identical channels, CH1..CH4)
`J1 INn` → 10 kΩ pull-down (R2/4/6/8) → **SN65LVDS1DBVR** driver (U1/3/5/7, C465731) → coupled pair CHn_P/CHn_N → **100 Ω 1 % 0805 termination** (R1/3/5/7, C17408) directly at the receiver pins → **SN65LVDS2DBVR** receiver (U2/4/6/8, C38204) → `J2 OUTn`.
- **Undriven input:** the 10 kΩ pull-down holds D low, so the channel outputs a defined LOW. The SN65LVDS2 also has open-input fail-safe.
- **Pin mapping:** I took the pinout from the KiCad library symbols SN65LVDS1DBV (1 VCC, 2 GND, 3 Z, 4 Y, 5 D) and SN65LVDS2DBV (1 VCC, 2 GND, 3 A, 4 B, 5 R). Y→A is the P net and Z→B is the N net. *I did not re-check this against the TI datasheet during the run.*
- **Bypass:** each IC has its own 100 nF 0603 X7R (C1–C8) within about 3 mm, connected through vias straight to the L2 GND / L3 +3V3 planes. Bulk is a 22 µF 1206 (C9) at the power input.
- **Power:** J3 is a 1×2 2.54 mm header (pin 1 +3V3, pin 2 GND). There is no regulator.

## Headers
J1 and J2 are 2×4 2.54 mm headers (C53055679). Odd pins carry signals CH1..CH4 (pins 1, 3, 5, 7). Each even pin next to a signal (2, 4, 6, 8) is GND, so every signal pin has its own adjacent ground.

## Stackup and impedance
- **Stackup:** JLCPCB 4-layer, 1.6 mm, **JLC04161H-7628**.
  - L1 signal, 35 µm Cu.
  - Prepreg 7628, 0.2104 mm, εr ≈ 4.4.
  - L2 solid GND plane.
  - Core.
  - L3 solid +3V3 plane.
  - Prepreg.
  - L4 GND pour plus a few signal escapes.
- **Pairs:** all four are on L1 as edge-coupled microstrip, **W = 0.20 mm, S = 0.20 mm**, over the unbroken L2 GND plane. No via, split or other-net copper sits under any pair on L2. Other nets' vias are only in the fan-out areas at the ends.
- **Impedance estimate (IPC-2141A):** Z0 = 87/√(εr+1.41)·ln(5.98h/(0.8w+t)) = 67.3 Ω, and Zdiff = 2·Z0·(1 − 0.48·e^(−0.96·s/h)) = **≈108.7 Ω**. That is inside 100 Ω ±15 % (85–115 Ω).
  - This is a closed-form estimate. A field-solver or JLCPCB impedance-calculator check was **not** done, so order with JLC impedance control and let them tune W.
- **Intra-pair skew:** each pair is drawn mirror-symmetric about its centre line (`scripts/b06.py`). The computed lengths are P = N = 20.877 mm, so the skew is 0.000 mm (≤ 0.1 mm), as recorded in `pair_lengths.txt`. There are no vias on the pairs.
- **Vias:** ordinary plated through vias only, 0.6/0.3 mm.

## Verification
kicad-cli DRC with schematic parity: 0 errors, 0 unconnected items, 0 parity issues. ERC: 0 errors.

## Known gaps
- I did not define a KiCad diff-pair net class or impedance rules in the project. The pair geometry is fixed by the script, not by DRC rules.
- `cpl.csv` rotations are not corrected for JLC rotation offsets, and Y values are negative (KiCad Y-up). Check SOT-23-5 orientation in JLC's preview.
- The pull-down sets a "defined LOW". If the customer wants the opposite idle state, change it to a pull-up.
- I generated the schematic with net labels rather than wires.
