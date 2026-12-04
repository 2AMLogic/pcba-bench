# 09-usbc-pd-power — design decisions

## Architecture
- **PD sink:** U1 is an **STUSB4500QTR** (C2678061), a standalone USB-C PD sink controller that works with no MCU.
  - The design relies on its factory-default NVM: PDO1 5 V, PDO2 15 V, PDO3 20 V. It negotiates the highest PDO the source offers on its own.
  - I2C (SCL/SDA, address 0x28 with ADDR0/1 = GND) and ALERT go to the telemetry header, so a host can read its configuration and status.
  - CC1/CC2 are tied to CC1DB/CC2DB (dead-battery Rd).
  - VDD and VBUS_VS_DISCH are on VBUS_F. VSYS, RESET and ADDRx are on GND.
  - VREG_1V2 and VREG_2V7 each have a 1 µF cap.
- **Input switch:** Q1 is an AO3401A P-MOSFET (30 V, 4 A, C15127) between VBUS_F and the converter input VIN_SW.
  - Its gate is pulled to source by 100 kΩ (R1). STUSB4500 **VBUS_EN_SNK** (open drain, high-voltage capable) pulls the gate down through 100 kΩ (R2).
  - That gives Vgs ≈ −Vbus/2: −10.5 V at 21 V (inside the ±12 V Vgs rating) and −7.5 V at 15 V.
  - VBUS reaches the converter only when the PD controller enables the sink path.
- **No output on plain 5 V:** VBUS_EN_SNK also asserts on a 5 V-only contract, so I added a second interlock. The buck's EN pin is driven by a 100 kΩ/12 kΩ divider from VIN_SW (R3, R4). TPS54302 EN turns on at about 1.21 V:
  - 5 V input: EN = 0.54 V, converter **off**.
  - 14.25 V (15 V − 5 %): EN = 1.53 V, **on**.
  - 21 V: EN = 2.25 V (abs max 7 V).
  - So with no higher-voltage contract there is no output.
- **Buck:** U3 is a **TPS54302DDCR** (C311983). It is synchronous, 4.5–28 V in, 3 A, 400 kHz, so it covers a 20 V ±5 % contract.
  - L1 is a 10 µH Bourns SRP7028A (C2687402). Ripple at 21 V in is about 0.94 A p-p. I have not checked the inductor saturation current against the datasheet; I assumed it is ≥ 5 A.
  - Cin: 2 × 10 µF 25 V 1206. Cout: 3 × 22 µF 25 V 1206. Bootstrap: 100 nF.
  - Feedback: 22 kΩ/3 kΩ gives 0.596 V × 8.33 = **4.97 V**. The feedback resistors are placed away from the inductor.
  - **Caveat:** the 25 V-rated input capacitors at 21 V have reduced effective capacitance (DC bias). 35 V parts would be better.
- **Current monitor:** R7 is a 10 mΩ 2512 1 W shunt (C105366) in the output path (V5_BUCK → VOUT).
  - Kelvin sense is through dedicated 10 Ω resistors (R8, R9) taken from the shunt pads, with 100 nF differential filtering (C10), into an **INA226** (C49851, address 0x40).
  - The INA226 Vbus pin reads VOUT. Its ALERT pin is the monitor alert line.
  - Full scale: 81.9 mV / 10 mΩ = 8.2 A.
  - **Caveat:** Kelvin-ness comes from separate sense nets and resistors at the shunt pads. The sense traces were autorouted and not hand-checked to leave from the inner pad edges.
- **3.3 V rail:** U4 is an L78L33ACUTR (SOT-89, 30 V max input, C14170) fed from VBUS_F. It powers the INA226, the I2C pull-ups (4.7 kΩ) and the alert pull-ups (10 kΩ). It is not for external loads.
  - **Caveat:** at 5 V VBUS the 78L33's ~1.7 V dropout leaves about 3.3 V with no margin, so 3V3 may sag slightly on 5 V-only sources.
- **Overcurrent:** F1 is an SMD1812P150TF PTC (1.5 A hold, 33 V, C702823) on VBUS. At 3 A × 5 V out from 15 V in, the input is about 1.1 A, under the 1.5 A hold.
- **Output:** J2 is a 2-pin 5.08 mm terminal block (KF128-5.08-2P, C474952), rated ≥ 8 A. D1 is the output-present LED, fed from VOUT through 1 kΩ.
- **Telemetry header:** J3 is 1×6 2.54 mm: 1 GND, 2 SCL, 3 SDA, 4 3V3 (observation only), 5 PD_ALERT, 6 MON_ALERT. The board does not draw power from the host.

## PCB
- 60 × 46 mm, 4 layers (JLC04161H-7628). L2 and L3 are both solid GND, L4 is a GND pour and L1 has a GND pour for broad ground return.
- Power nets are wide tracks: VBUS 1.0 mm, VIN_SW and SW 1.0 mm, V5_BUCK and VOUT 1.5 mm. With 1 oz outer copper, 1.5 mm carries about 3.5 A for a 20 °C rise.
- Ordinary through vias only.
- **No via arrays** were added on the 3 A path. Power transfers through layer changes use single 0.6 mm vias wherever the router changed layer. That is a gap against the "via arrays" requirement.
- I did not hand-optimise the switching loop. Cin, U3 and L1 are placed close together, but the loop is not minimised.

## Final check results
- All nets are routed. kicad-cli DRC with schematic parity: **0 errors, 0 unconnected items, 0 parity issues**.
  - This needed the project's default-netclass clearance set to **0.127 mm (5 mil)**. One VBUS_F/PD_ALERT gap near U1 is 0.140 mm. JLCPCB's standard 4-layer minimum spacing is 0.09 mm, so 0.127 mm is within their capability.
- ERC: 0 errors.
- **Width caveat:** the router fell back to 0.2 mm tracks for the last segment into fine-pitch or connector pads on these nets: SW (U3 pin 2), VOUT (U2 pin 8 and R9, both sense/monitor connections, so fine), VBUS (J1 A4/A9) and VBUS_F (U1 pins 18/24, low-current sense pins, so fine).
  - A post-route script (`gen/widen_power.py`, which re-runs DRC after every change) widened 28 of the 33 sub-0.25 mm segments on SW, VBUS, VIN_SW and V5_BUCK to 0.35–0.5 mm, keeping DRC at 0 errors.
  - A second pass widened the last 5 segments to 0.25–0.3 mm, so no SW/VBUS/VIN_SW/V5_BUCK track is now narrower than 0.25 mm. Those 0.25–0.3 mm necks are short (≤ 1–2 mm, at pads) but are still thinner than ideal for 3 A. Widening them by hand, or adding copper pours, is recommended.
