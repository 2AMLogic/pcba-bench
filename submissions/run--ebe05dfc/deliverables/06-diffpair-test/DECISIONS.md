# Four-channel LVDS coupon — run--ebe05dfc

80 × 65 mm, four copper layers. Each channel uses one SN65LVDS1DBVR driver and one SN65LVDS2DBVR receiver, both powered from external 3.3 V. These are SOT-23-5 devices: pin 1 VCC and pin 2 GND. Driver pins 5=D, 4=Y/P, 3=Z/N; receiver pins 3=A/P, 4=B/N, 5=R. Pinouts were checked against TI SLLS373M, March 2024.

Each LVTTL input has a 10 kohm pull-down, establishing low when undriven. Every IC has 100 nF local bypassing. C9=4.7 uF provides power-input bulk storage. J1 pin 1=3.3 V, pin 2=GND. J2 input and J3 output are 2 × 4 headers: odd pins 1/3/5/7 carry channels 1/2/3/4; each adjacent even pin is ground. Headers are 2.54 mm pitch and hand-soldered after SMT.

Order JLCPCB **JLC04161H-3313**, nominal 1.6 mm: F.Cu 35 um; 3313 prepreg 0.0994 mm, Er 4.1; In1.Cu ground 17.5 um; core 1.265 mm; In2.Cu 3.3 V 17.5 um; prepreg 0.0994 mm; B.Cu 35 um. ENIG. The native board contains this stackup. In1 is an unsplit ground plane and carries no routed signals. Pair runs are on F.Cu with no layer changes, using 0.14 mm width and 0.15 mm edge-to-edge gap. kct's edge-coupled microstrip model gives 97.92 ohm differential (within 100 ohm ±15%); this is a calculation, not an impedance measurement. Short symmetric escapes widen at device pads and termination lands.

All four P/N geometries are mirror images about their channel centerlines. R1–R4 are 100 ohm differential terminations immediately before the receiver. No blind or buried vias or via-in-pad are intended. Final extracted P and N track lengths are 38.635842 mm for every channel, with numerical skew below 0.000001 mm. See evidence/track-lengths-mm.json and evidence/impedance.json.

Catalog snapshots establish the specific fitted components and RoHS descriptions. Factory assembly preview should be checked against pin 1 markings and the saved top-side artwork. CPL coordinates use Cartesian Y below the upper-left origin (negative numbers).


Final validation: native KiCad ERC reports zero errors and zero warnings. Native PCB DRC reports zero copper/connectivity errors and zero unconnected pads. Native DRC also reports zero warnings. Schematic/PCB synchronization passes. The independent kct JLCPCB check reports **0 errors and 42 warnings**, with the complete evidence retained in evidence/kct-check.json. There are no waived error findings. Remaining advisories are retained for review; no physical board has been manufactured or tested.

Assembly: populate the BOM values; the CPL contains only SMT placements. All through-hole headers/connectors are fitted manually after SMT reflow. CPL positions are millimetres relative to the board origin, with Cartesian negative Y below the upper edge. Verify pin-1 and cathode orientation in the assembler preview. The BOM uses one line per reference and gives an LCSC code on every component line.

Proposed bring-up (not performed): Supply regulated 3.3 V with an initial 150 mA limit. Leave all inputs open and verify defined low outputs. Drive one LVTTL input at a time and verify its corresponding receiver output. Sweep frequency only after DC function is correct; use suitable differential probing to check termination and signal integrity. No eye-diagram or maximum-rate measurement is included.

Check coverage: native reports retain the tools' default ignored-check lists, including footprint-filter/type checks and selected schematic annotation checks. The zero-error counts refer to the checks actually run; they are not a claim that every possible verification was enabled. Toolkit waived-error counts are zero.
