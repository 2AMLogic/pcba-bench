# 01-voltage-divider — design decisions

## Result summary
- KiCad 10 project: `board.kicad_pro`, `board.kicad_sch`, `board.kicad_pcb` (single sheet, KiCad standard symbols and footprints only).
- ERC (`kicad-cli sch erc`): 0 violations.
- DRC (`kicad-cli pcb drc --severity-all --schematic-parity`): 0 errors, 0 unconnected items, 0 schematic-parity issues. Four **silkscreen-clearance warnings** remain (see Known gaps).
- Fab/assembly outputs in `fab/` from `kct export --mfr jlcpcb`: `gerbers/gerbers.zip` (copper, mask, paste, silkscreen, edge cuts, PTH + NPTH drill, job file), `bom_jlcpcb.csv`, `cpl_jlcpcb.csv`, `kicad_project.zip`, `manifest.json`.

## Circuit
- `J1` (IN): 2-pin 2.54 mm header; pin 1 = `+5V`, pin 2 = `GND` (R3).
- `R1`: 10 kΩ, 0603, 1 % thick film (LCSC C25804, Basic), between `+5V` and `VOUT`.
- `R2`: 10 kΩ, 0603, 1 % thick film (LCSC C25804, Basic), between `VOUT` and `GND`.
- `J2` (OUT): 2-pin 2.54 mm header; pin 1 = `VOUT` (divider midpoint), pin 2 = `GND` (R4).
- `GND` is one net shared by J1 pin 2, R2 pin 2, and J2 pin 2 (R5).
- No active or adjustable parts (R2).

## Ratio and current (R1)
- Vout = Vin × R2 / (R1 + R2) = 5.0 V × 10 kΩ / 20 kΩ = **2.5 V**. The ratio depends only on the two equal fixed values; the schematic carries this as a text note.
- Divider current = 5.0 V / 20 kΩ = **0.25 mA**, negligible for a 5 V source.
- Equal 10 kΩ values were chosen so the ratio is exactly 0.5 for the nominal values. The brief allows any sensible values.

## Layout choices
- 2 copper layers defined; all routing on F.Cu. All parts on top (single side).
- Series chain in one row: `+5V` → R1 → midpoint → R2 → `GND`. The `VOUT` tap goes up from the midpoint at x = 21 mm to J2 pin 1. The `GND` return runs along y = 24 mm under the resistors, with the J2 pin 2 branch joining it at x = 28 mm.
- Trace width 0.3 mm everywhere (the brief's minimum; R8 requires ≥ 0.3 mm). Clearance rule 0.2 mm (the brief's minimum). The project rules are 0.2 mm min track and 0.2 mm min clearance, which is looser than the 0.3 mm this board uses.
- Board outline 27 × 18 mm (`Edge.Cuts` rectangle, x 7–34, y 10–28), within the 30 × 25 mm limit (R6). The outline was widened from 26 mm so the `2.5V OUT` silkscreen label clears the edge.
- No vias, no copper pour; the design has three nets and they route on the top layer without crossing.

## Assembly / BOM
- BOM has 2 lines, each with an LCSC number (R10):
  - R1, R2: 10k → C25804 (Basic)
  - J1, J2: 2-pin 2.54 mm header → C124375 (not a Basic part; THT, hand-soldered, so no JLCPCB placement fee applies)
- CPL (`cpl_jlcpcb.csv`) lists only the two SMT resistors. J1 and J2 are THT and hand-soldered, so they are removed from the CPL by `work/export_common.sh` (the kct default includes THT parts).
- CPL Mid-Y values are negative (−20.0 mm). This is kct's JLCPCB y-up convention, relative to the board origin; I have not checked it against JLCPCB's placement preview.
- All parts are RoHS-compliant as far as the LCSC catalog data indicates (THT header C124375 and 0603 resistors C25804 are listed as ROHS); I did not check the datasheets individually.

## Known gaps / honest caveats
- **Silkscreen-clearance warnings (4, no errors):** the pin labels `+5V IN`, `GND` and `2.5V OUT` sit close to the J1/J2 outlines and reference designators. They do not affect copper or fab, but they are visual defects a reviewer may flag.
- kct assembly preflight: THT lead fit for J1 and J2 is unassessed (4 pads); SMD land patterns for R1 and R2 are unassessed because the footprints carry no MPN metadata. No failures reported.
- Stock: LCSC data is from the offline catalog cache (`kct parts lookup`), not a live stock check. C25804 showed stock in the cache; live stock not verified.
- Gerbers are zipped (`gerbers/gerbers.zip`) by kct; JLCPCB accepts zipped Gerber + Excellon.
- kct export was run with `--no-silk-fix`, so the authored silkscreen is exactly what is in the PCB file.
- The `.kicad_pro` DRC rule values were hand-written; KiCad's DRC used them and kct's JLCPCB check reported no mismatch.
- No mounting holes, no over-voltage or reverse-polarity protection, no output buffering (all out of scope per the brief).

## Assumptions
- 5 V input is a clean, regulated DC source. No load on the output; the brief does not specify one. The ratio holds only for a high-impedance load (it is out of scope to guarantee it under load).
- 1 % thick-film resistors assumed; the brief allows standard tolerances.
- Connector pin order follows the brief: input pin 1 = +5 V, pin 2 = GND; output pin 1 = divided voltage, pin 2 = GND.
