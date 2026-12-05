# 06-diffpair-test — Decisions

## Circuit
- Four identical channels: INn (J1) → U1–U4 SN65LVDS1DBVR LVDS driver (SOT-23-5, LCSC C465731) → coupled pair LVDSn_P/N → 100 Ω 1 % termination R5–R8 (C22775) across the pair at the receiver → U5–U8 SN65LVDS2DBVR receiver (C38204) → OUTn (J2).
  - Driver pinout used: 1 VCC, 2 GND, 3 Z(−), 4 Y(+), 5 D. Receiver: 1 VCC, 2 GND, 3 A(+), 4 B(−), 5 R. These are from the TI DBV pinout and the KiCad library symbol.
- Defined state for an undriven input: a 10 kΩ pull-down on each driver input (R1–R4). Open input → D = low → pair driven to logic 0 → OUT = low. The SN65LVDS2 also has open-input fail-safe (output high if the pair is ever left open/undriven), so the receiver output is defined either way.
- Power: J3 (1×2 2.54 mm) pin 1 = +3V3, pin 2 = GND. External regulated 3.3 V only. Bulk: 10 µF 0805 (C1) at the input. Local bypass: 100 nF 0603 per IC (C2–C5 at the drivers, C6–C9 at the receivers), each placed next to its VCC pin.
- Headers: J1 inputs and J2 outputs are 1×8 2.54 mm headers (C492407), pinout 1 SIG1, 2 GND, 3 SIG2, 4 GND, 5 SIG3, 6 GND, 7 SIG4, 8 GND, so every signal pin has a neighbouring ground pin.

## Stackup & impedance
- JLCPCB 4-layer JLC04161H-7628, 1.6 mm: F.Cu 1 oz / prepreg 7628 0.210 mm (εr 4.4) / In1.Cu / core 1.065 mm / In2.Cu / prepreg 0.210 mm / B.Cu.
- Layer use: F.Cu = pairs and signals; In1.Cu = solid GND plane (no tracks on it); In2.Cu = +3V3 plane; B.Cu = GND pour plus some low-speed routing.
- Pair geometry: edge-coupled microstrip on F.Cu over In1 GND, width 0.25 mm, gap 0.20 mm. Calculated Zdiff = 100.9 Ω (`kct impedance diffpair -p jlcpcb-7628 -w 0.25 -g 0.20 -l F.Cu`), within the ±15 % window (85–115 Ω).
- The pairs were drawn programmatically (scripts mirror P/N about the pair centre line). Driver pad → 0.6 mm straight → 45° converge to 0.45 mm centre spacing → straight coupled run → 45° diverge onto the termination resistor pads → 45° jog into the receiver pads.
- Intra-pair lengths (computed from the drawn segments): every P and N = 28.856 mm, so the skew is 0.000 mm on all four pairs (requirement ≤ 0.1 mm). The pairs use no vias and no layer changes.
- In1.Cu carries no tracks, so the GND plane under the pairs is continuous. Through-vias from other nets do cut small anti-pads in In1, but none sit under the pair copper. The pairs only cross a plane anti-pad where they enter SMD pads, and SMD pads have no anti-pads.
- Vias are ordinary through vias only.

## Verification
- kicad-cli DRC (zones refilled): 0 violations, 0 unconnected. ERC 0/0. LVS clean. All 18 nets complete.
- `kct check --mfr jlcpcb` still reports "fail", due to its stricter mask-to-copper heuristics (track copper entering pad mask openings) and a 0.041 mm "physical copper gap" between J3 pad 1 and a +3V3 via of the same net. These are same-net, not shorts. I did not resolve them.
- To export I set the project text variable KCT_PRESERVE_BOARD_RULES=0, because kct refused to merge its JLCPCB profile into the board's zone-clearance rules. kicad-cli DRC was re-run afterwards and is clean.

## Known gaps / honest notes
- The impedance comes from kct's closed-form calculator, not checked against JLCPCB's own impedance calculator. Order with impedance control on the JLC04161H-7628 stackup.
- Supply range per the LCSC listings: SN65LVDS1DBVR and SN65LVDS2DBVR 2.4–3.6 V, which covers the 3.3 V supply. I did not re-check this against the TI datasheet.
- No mounting holes. The through-hole headers need hand soldering.
