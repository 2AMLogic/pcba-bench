# 05 Sensored BLDC motor controller — DECISIONS

## Status (read first)

**Partial attempt. Not fabrication-ready. The motor power stage is not designed.**

- Scope done: input protection, 5 V buck, 3.3 V LDO, STM32 core, Hall inputs, RUN input, speed pot, fault LED, SWD header, and separate connectors for DC in, Hall, RUN, SWD and motor phases.
- Scope **not done**: the three half-bridges, gate drivers, MOSFETs, phase-current sense, comparator fault path, and the PWM/enable wiring from the MCU to a bridge. Requirements R1, R2 (PWM/enable part), R3 and R12 (exposed-pad power parts) are therefore not met. The motor phase connector (J4) is wired to nothing.
- Schematic: `board.kicad_sch` (single sheet, KiCad 10 format). ERC: 0 errors; 3 `isolated_pin_label` warnings (PHA, PHB, PHC: phase connector not yet driven) and 4 `lib_symbol_mismatch` warnings (embedded symbols vs `lib/custom.kicad_sym`).
- PCB: `board.kicad_pcb`, outline 70 × 90 mm, 2-layer stackup as written (at most 4 layers allowed). Footprints are placed on a coarse grid by script. **No routing. 75 unconnected items.** DRC: 4 silkscreen-edge, 3 silkscreen-overlap, 2 copper-edge warnings, plus the unconnected items.
- Fab outputs: **not generated** (no Gerbers, drill or CPL), because the board is unrouted and the power stage is missing. `fab/bom.csv` exists but has `TBD` LCSC numbers on 9 lines, so it does not satisfy "an LCSC part number on every line".

## Requirement status (against requirements.toml)

| Req | Status | Note |
|---|---|---|
| R1 bridge 12–24 V, 0.5 A/1 A | Not done | No power stage. |
| R2 MCU reads Hall, controls each phase PWM/enable | Partial | Hall inputs PA1–PA3 are wired; no PWM/enable outputs to a driver exist. |
| R3 comparator fault, interrupt, bridge shutdown | Not done | |
| R4 Hall 5 V-tolerant inputs, pull-ups, +5 V/GND on connector | Done in schematic | 4.7 kΩ pull-ups to +5 V; J3 pins +5V, GND, H1–H3. PA1–PA3 5 V tolerance **not checked** against the RM0008 table. |
| R5 reverse polarity, fuse, TVS, bulk on 24 V | Done in schematic | Schottky in series (≈0.3–0.5 V drop at 1 A), 3 A fuse, TVS 26 V standoff (above 24 V), 100 µF 50 V bulk. Parts are "class" descriptions, LCSC TBD. |
| R6 5 V rail, ≥20 mA to Hall, thermal at 24 V | Partly done | LM2596S-5.0-class buck to 5 V (efficient at 24 V). AMS1117-3.3 from 5 V: dissipation at 50 mA ≈ (5.0−3.3)·0.05 ≈ 0.085 W (estimate). Buck thermal not calculated. |
| R7 in-system programming header | Done | 6-pin SWD (hand-solder THT). |
| R8 RUN connector, open = stop | Done in schematic | 10 kΩ pull-down on RUN_IN (PB13); switch connects +3V3. The motor-stop action is not implemented (no drive). |
| R9 adjustable speed control to ADC | Done in schematic | 10 kΩ Bourns 3296W-class pot, wiper to PA0 (ADC), ends at GND and +3V3. |
| R10 fault LED from MCU | Done in schematic | Red 0603 LED on PB12 via 470 Ω (≈2.8 mA at Vf 2.0 V assumed). |
| R11 separate connectors | Partly done | Five distinct connectors exist (DC in J1, Hall J3, RUN J5, SWD J2, phases J4). J4 has no circuit behind it. |
| R12 exposed pads soldered with thermal path; trace sizing | Not done | Nothing routed; no thermal vias. |
| R13 ≤70 × 90 mm, ≤4 layers, 1 oz | Outline and stackup set | Not routed; 1 oz is the default. |

## Assumptions and choices

- MCU: STM32F103C8T6 (LCSC C8734, verified in board 04 search). Same pin map as board 04, using the internal 8 MHz RC oscillator (no crystal).
- Buck: LM2596S-5.0 class TO-263-5. Pinout assumed: 1 VIN, 2 OUT (SW), 3 GND, 4 FB, 5 ON/OFF. FB tied to +5 V and ON/OFF tied to GND (always on). **Pinout from memory, not checked against a datasheet.**
- Catch diode, 33 µH inductor and output cap sized for a 2 A-class buck, as a placeholder. Actual values are not calculated.
- Inductor footprint `L_12x12mm_H8mm` is oversized for a 2 A buck. A smaller inductor would be chosen in a real design.
- Electrolytic footprint placeholders: `CP_Elec_6.3x5.4_Nichicon` is used for both the 100 µF 50 V bulk and the 220 µF 16 V output. That footprint cannot hold those ratings; the placeholder is wrong and must be replaced.
- Hall pull-ups go to +5 V, matching open-drain sensors per the brief.
- RUN: pull-down to GND on the MCU side so an open switch reads as stop.
- Speed pot is powered from +3V3 so the ADC never sees more than 3.3 V.

## Known gaps and possible errors

1. **Power stage missing:** 3 half-bridges, gate drivers, MOSFETs, shunt, comparator and fault path. This is the core of the brief and the largest gap.
2. **PCB unrouted** (75 unconnected items). Footprints are placed roughly; some THT parts are near the edge and silkscreen overlaps.
3. **No fab outputs** (Gerbers, drill, CPL). Not generated, so there is nothing to send.
4. **BOM incomplete:** 9 lines have `TBD` LCSC numbers (two electrolytic caps, Schottky, TVS, catch diode, fuse, inductor, buck regulator, 4.7 kΩ resistors). Others have LCSC numbers that were recalled and not checked (C14663, C15850, C12891, C25804, C23179, C2286). Only C8734 and C6186 were verified.
5. **Pinouts from memory:** buck (LM2596S), and the MCU pin map (also used in board 04, where it is also unverified).
6. **Thermal:** no thermal analysis of the buck or the LDO beyond the estimate above.
7. **Silkscreen** overlap and edge warnings from automatic reference placement.
8. **Hall-sensor 5 V tolerance** (PA1–PA3) not checked in the datasheet.
9. Hand-solder items excluded from assembly: J1, J2, J3, J4, J5, RV1.
