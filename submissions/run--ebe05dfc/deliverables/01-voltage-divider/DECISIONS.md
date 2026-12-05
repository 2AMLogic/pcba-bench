# Passive voltage divider — run--ebe05dfc

30 × 25 mm, two copper layers, 1 oz, 1.6 mm FR-4. Two fixed 10 kohm ±1% 0603 resistors (C25804) form the divider. J1 pin 1 is VIN, J2 pin 1 is VOUT; pin 2 of each is common ground. Both headers have 2.54 mm pitch and are hand-soldered.

Nominal VOUT = VIN × R2/(R1+R2) = 0.5 VIN, or 2.5 V at 5 V. Divider input current is 250 uA. Each resistor dissipates 0.625 mW, well below 100 mW. Independent ±1% tolerances give an unloaded ratio of 0.495 to 0.505 (2.475–2.525 V at 5 V). Output Thevenin resistance is 5 kohm. Loading changes the ratio; output buffering and load regulation are explicitly out of scope. A 10 Mohm voltmeter changes the nominal output to about 2.49875 V.

Top-side components, minimum track width 0.3 mm, copper clearance 0.2 mm. The outline, pin functions and unbuffered nature are marked on silkscreen. No special fabrication process.

BOM includes the two hand-fit headers; CPL contains the SMT resistors only. Placement coordinates use the upper-left board origin with Cartesian Y (negative below that origin). Factory preview must retain the delivered orientation. Every part has a live catalog snapshot under evidence/ identifying the MPN, package, RoHS status and datasheet link.

Saved evidence includes ERC, native KiCad DRC, kct manufacturer checks, schematic/PCB sync, connectivity, netlist, schematic PDF and PCB SVG. Gerbers/drills derive from the final PCB.

Known limitations: no prototype or measured ratio test. Catalog stock is not reserved. No functional requirement is intentionally omitted; check reports are the authoritative validation results.

Proposed bring-up (not performed): Apply 5 V; use a high-impedance meter to compare VOUT/VIN against 0.495–0.505. Verify common ground between both headers. No loaded-output regulation is expected.

Check coverage: native reports retain the tools' default ignored-check lists, including footprint-filter/type checks and selected schematic annotation checks. The zero-error counts refer to the checks actually run; they are not a claim that every possible verification was enabled. Toolkit waived-error counts are zero.
