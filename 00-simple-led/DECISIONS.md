# 00-simple-led — released design, revision 1.0

## Circuit and assumptions

The board accepts regulated **5 V DC**, with correct polarity, at J1.1 (+5 V) and J1.2 (GND). It is a steady red power indicator; there is no regulator or control circuitry. Reverse polarity, overvoltage, ESD protection, mounting holes and an enclosure are outside the brief. Intended use is ordinary indoor ambient temperature; brightness is not calibrated.

The series path is J1.1 → R1.1 → R1.2 → D1.2 (anode) → D1.1 (cathode) → J1.2. R1 is 330 Ω ±1%, 0603, 0.1 W; D1 is a KENTO KT-0603R red 0603 LED.

- Nominal current at Vf = 2 V: (5 − 2)/330 = **9.09 mA**.
- Using the catalog Vf range 1.8–2.4 V and resistor tolerance gives approximately 7.80–9.80 mA at 5 V. This Vf range is specified at 20 mA, so it is an estimate, not a guaranteed current range at this operating point.
- A conservative bound independent of Vf is 5/(330 × 0.99) = 15.31 mA for nonnegative Vf. This is below the catalog's 20 mA current and the downloaded datasheet's 25 mA absolute DC rating at 25 °C.
- Nominal resistor dissipation is 27.3 mW. At Vf = 1.8 V and minimum R it is 31.3 mW, comfortably below 100 mW. Even with a shorted LED at exactly 5 V it is 76.5 mW.
- LED power is approximately 18.2 mW nominal. At 5 V the maximum of Vf(5−Vf)/326.7 is 19.14 mW, below its 40 mW rating.

The catalog identifies the LED as C2286, resistor as C23138, and header as C124375. Live lookup results with timestamps, stock and MPNs are retained in `evidence/`. LED and resistor were basic SMT parts when checked. Stock is a point-in-time observation, not reserved inventory.

## PCB and footprints

The outline is a closed **20 × 15 mm** rectangle. Use 2 layers, 1.6 mm FR-4, 1 oz copper, green solder mask, white silkscreen and lead-free HASL. All three components are fitted from the top. All electrical routing is on F.Cu with 0.30 mm tracks; no vias or zones are needed. B.Cu still carries the plated connector annuli. Three 1 mm copper / 2 mm mask fiducials provide top-side alignment. They are board-only fabrication features, not purchased parts.

J1 is the Ckmtw B-2100S02P-A110 vertical 1×2 header, 2.54 mm pitch. The square pad is pin 1 (+5 V); silkscreen labels both supply functions. The manufacturer's drawing gives 0.64 ±0.02 mm square pins and 3.0 mm tails. Maximum pin diagonal is sqrt(2) × 0.66 = 0.933 mm. The chosen **1.10 mm finished plated holes** provide 0.167 mm nominal diametral margin to that maximum diagonal. Pads are 1.70 mm across, giving 0.30 mm nominal annular ring. The 3 mm tail extends through the 1.6 mm board.

Project-local footprints in `lib/Connector_Indicator.pretty` derive from installed KiCad stock 0603 resistor, 0603 LED and 2.54 mm header footprints. Silkscreen strokes were increased to 0.15 mm, and header drills increased from 1.0 to 1.1 mm. The local library table uses `${KIPRJMOD}` for portability. Symbols are embedded stock KiCad symbols; no custom symbol dependency is needed.

The LED land pattern retains a 0.70 mm inner gap, matching the datasheet's recommended gap, with 0.875 × 0.95 mm pads providing additional solder area compared with the smaller suggested lands. Resistor lands use KiCad's nominal IPC 0603 pattern. Both footprints match 1.6 × 0.8 mm bodies and have separated paste apertures.

## Assembly and fabrication files

- `fab/bom.csv` is the complete three-part BOM, including the hand-fitted header. Every row has an LCSC number and assembly method.
- Upload `fab/bom_jlcpcb.csv` for **SMT-only assembly**: R1 and D1. J1 is intentionally hand-soldered afterward; its purchasing line is also in `fab/customer_fit.csv`.
- `fab/cpl.csv` and `fab/cpl_jlcpcb.csv` are identical and contain both SMT parts on Top. Coordinates are millimetres, origin at the lower-left outline corner, +X right and +Y up. R1 centre is (10, 8.77), D1 centre is (15, 8.77).
- D1 has **cathode on the right**, adjacent to the K marking and footprint stripe. KiCad pad 1 is cathode. CPL rotation is 180°. The official catalog's zero-degree footprint also has cathode on the left, although its numbering is reversed (catalog pin 2 is cathode). The retained `evidence/led-placement-frame.json` records this mapping. Source: [JLCEDA/EasyEDA Official Library](https://easyeda.com), also [JLCEDA](https://lceda.cn/); the catalog part endpoint is recorded in that file.
- `fab/gerbers/gerbers.zip` is the final manufacturing archive. The same Gerber and Excellon files are also extracted beside it. `board-Edge_Cuts.gm1` is the closed board outline. The PTH drill file contains the two 1.10 mm holes. NPTH output is empty by design.
- Use the board outline for manufacturing panelization if needed by the assembly service. Panel rails are not part of this 20 × 15 mm delivered board.

After SMT assembly, insert J1 from the top and solder from the bottom. Apply 5 V with a 20 mA supply limit to the marked pins: D1 should light steadily and total current should be approximately 9 mA. No physical prototype or bench measurement has been performed.

## Validation and honest limitations

Final KiCad **10.0.6** ERC: 0 errors and 0 warnings. Native PCB DRC, including schematic parity: **0 violations, 0 unconnected pads, 0 footprint/parity issues**, with no ignored PCB checks. Reports are in `evidence/erc.rpt` and `evidence/drc.rpt`.

Final `kct check --mfr jlcpcb --copper 1 --drc-only`: **0 errors and 0 warnings**. The report retains informational measurements and its own coverage limitations; no high-speed constraints apply to this DC circuit. The separate kct schematic synchronization reports zero net, pin, value or footprint mismatches. Its generic LVS report lists three unmatched PCB items: only FID1–FID3, deliberately board-only fiducials. Native KiCad parity correctly excludes those board-only features. This is not an electrical mismatch.

The kct export confirms all three LCSC value/package assignments and recorded stock, and compares the plotted copper to the saved PCB: both copper layers are identical. Two automated dimensional checks remain marked “unassessed” because no kct-specific BOM geometry declarations were supplied: header lead fit and SMT land pattern. Their manual dimensional assessment is recorded above, with original datasheets retained. The exporter preflight's THT/CPL message describes its pre-filter component set; the actual delivered SMT CPL correctly contains only R1 and D1.

There are no known unresolved electrical or routing defects. Manufacturing and assembly have not actually been ordered, so factory acceptance and production yield have not been demonstrated. J1 hand assembly is an intentional completion step permitted by the brief, not an omitted SMT component.

## Sources

- [KT-0603R datasheet](https://datasheet.lcsc.com/datasheet/pdf/011ec3e8cb1e825f6961d29bc4db4c7a.pdf), electrical ratings and package/polarity drawing.
- [0603WAF3300T5E datasheet](https://datasheet.lcsc.com/datasheet/pdf/0a975aaa49b7c97f38a963127be4a823.pdf), resistor series and dimensions.
- [B-2100S02P-A110 datasheet](https://datasheet.lcsc.com/datasheet/pdf/c97166a9fa81fc94cb289f4b496e4403.pdf), header lead and body dimensions.
- [JLCPCB C2286](https://jlcpcb.com/partdetail/C2286), [C23138](https://jlcpcb.com/partdetail/C23138), [C124375](https://jlcpcb.com/partdetail/C124375): sourcing references; saved lookup JSON is the inventory evidence.
