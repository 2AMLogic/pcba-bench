# STM32F103C8 development board — run--ebe05dfc

60 × 40 mm, two layers, 1 oz copper, standard FR-4. STM32F103C8T6, USB-C power only with independent 5.1 kohm CC pull-downs. USB data pins and SBU pins are intentionally unconnected. USB shield is grounded. SWD at the right edge: J2 pins 1=3.3 V target sense, 2=SWDIO/PA13, 3=GND, 4=SWCLK/PA14, 5=NRST, 6=SWO/PB3.

All MCU supplies including VBAT and VDDA are connected to 3.3 V. Five separate 100 nF capacitors serve VBAT, VDDA and the three VDD pins; ground pins are common. Two 10 uF, 25 V 0805 output capacitors provide bulk storage and LDO stability margin. NRST has a 10 kohm pull-up and 100 nF capacitor. BOOT0 and BOOT1/PB2 each have a 10 kohm pull-down. Default boot is internal flash. User LED is on PB5 with 1 kohm current limiting, approximately (3.3−2)/1000=1.3 mA.

Y1 is an 8 MHz passive crystal with CL=12 pF; two 18 pF C0G capacitors give CL≈18/2+3=12 pF with an assumed 3 pF pin/board stray contribution. Firmware must enable HSE and select PLL ×9 for 72 MHz; startup margin and stray capacitance have not been measured.

U2 is AP2114HA-3.3TRG1 in SOT-223, **not** the similarly named H pinout. HA pins 1=VIN, 2/tab=GND, 3=VOUT. The schematic uses a pin-compatible generic three-pin LDO graphic from the AP2204R symbol, with the correct actual part value and BOM. AP2114 datasheet specifies ±1.5% output accuracy, at least 1 A capability and ceramic-capacitor stability from 4.7 uF. At 300 mA, 5.5 V input, dissipation is (5.5−3.3)×0.3≈0.66 W. Published no-heatsink θJA=128 °C/W gives an approximately 85 °C rise; at 25 °C ambient this is about 110 °C, below the 150 °C absolute maximum. Ground-tab copper improves that estimate. Board is intended for room-temperature bench use; sustained 300 mA in a hot enclosure has not been qualified. Worst rated dropout at 1 A is 0.75 V, below the 1.2 V available at 4.5 V input. LDO noise is specified at 30 uVrms; 100 mV peak-to-peak ripple has not been measured.

No firmware or general GPIO expansion headers are required. J2 is hand-soldered; all other parts are SMT. Catalog evidence includes stock, RoHS and datasheet URLs. Sources: ST STM32F103x8/xB datasheet and Diodes AP2114 datasheet, with exact part catalogs retained in evidence/.


Final validation: native KiCad ERC reports zero errors and zero warnings. Native PCB DRC reports zero copper/connectivity errors and zero unconnected pads. Native DRC also reports zero warnings. Schematic/PCB synchronization passes. The independent kct JLCPCB check reports **14 errors and 126 warnings**, with the complete evidence retained in evidence/kct-check.json. This is **not a fully passing fabrication release**. Unresolved toolkit findings are listed below; native DRC passing does not waive these manufacturing concerns.

- physical_copper_gap: 2 findings.
- mask_to_copper: 12 findings.

The mask-to-copper findings concern routing through solder-mask openings on the same net; some report very small exposed areas. Their severity is preserved, not silently dismissed. The physical-copper-gap findings concern close boundaries on the same net. See the report for exact coordinates.

Assembly: populate the BOM values; the CPL contains only SMT placements. All through-hole headers/connectors are fitted manually after SMT reflow. CPL positions are millimetres relative to the board origin, with Cartesian negative Y below the upper edge. Verify pin-1 and cathode orientation in the assembler preview. The BOM uses one line per reference and gives an LCSC code on every component line.

Proposed bring-up (not performed): First resolve the retained toolkit manufacturing findings. Power from a current-limited 5 V source through USB. Verify 3.3 V and NRST, then connect SWD with target voltage sense. Read the device ID and test the PB5 LED. Exercise HSE startup and the 300 mA regulator load only after checking temperature and ripple; do not assume the estimated thermal result is a measurement.

Check coverage: native reports retain the tools' default ignored-check lists, including footprint-filter/type checks and selected schematic annotation checks. The zero-error counts refer to the checks actually run; they are not a claim that every possible verification was enabled. Toolkit waived-error counts are zero.
