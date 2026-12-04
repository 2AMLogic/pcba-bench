# 5 V power indicator — run--ebe05dfc

25 × 20 mm, two layers, 1 oz copper, 1.6 mm FR-4. All parts on top. J1 is a hand-soldered 2.54 mm header: pin 1 = +5 V, pin 2 = GND. Use regulated 5 V DC; reverse-voltage protection is out of scope.

D1 is the red KENTO KT-0603R (C2286), catalog Vf 1.8–2.4 V, 20 mA continuous. R1 = 330 ohm ±1%, 0.1 W (C23138). Nominal current at Vf = 2 V is (5−2)/330 = 9.09 mA. At Vf = 1.8 V and minimum resistor value it is 9.80 mA. Maximum resistor dissipation is approximately 32 mW, below its 100 mW rating.

Every copper connection uses an explicit trace. Minimum track width 0.3 mm and clearance 0.2 mm. No vias are needed. Standard JLCPCB process; no special options.

Assembly: BOM includes all fitted parts, including the hand-fit header. CPL includes SMT parts only. KiCad front-view origin is the upper-left board corner; CPL Y is inverted to Cartesian coordinates, hence negative Y values. D1 pad 1 is cathode; footprint cathode bar and board assembly drawing identify it. Review the factory placement preview against that polarity marking.

Live catalog snapshots and datasheet URLs for every BOM part are under evidence/. Catalog descriptions identify these parts as RoHS. Evidence also contains ERC, both DRC engines, schematic/PCB sync, copper connectivity, netlist, schematic PDF and PCB SVG. Fabrication files are generated from the final saved PCB.

Known limitations: no physical prototype or measured brightness/current test. Stock is a point-in-time catalog observation, not a purchasing reservation. No functional requirement is intentionally omitted. See the saved check reports for actual validation results.

Proposed bring-up (not performed): Apply 5 V with a 20 mA current limit; confirm steady red indication and approximately 9 mA input current. Confirm polarity before power-up.

Check coverage: native reports retain the tools' default ignored-check lists, including footprint-filter/type checks and selected schematic annotation checks. The zero-error counts refer to the checks actually run; they are not a claim that every possible verification was enabled. Toolkit waived-error counts are zero.
