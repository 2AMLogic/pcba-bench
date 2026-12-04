# Charlieplexed 3 × 3 display — run--ebe05dfc

45 × 50 mm, two layers, 1 oz copper, 1.6 mm FR-4. Nine red KT-0603R LEDs occupy a regular 3 × 3 grid. U1 is ATtiny85-20SU in the **wide 5.3 mm SOIC-8** package. All SMT parts are on the top side.

Four matrix lines are driven through identical 390 ohm ±1% resistors: L0 from PB0/MOSI, L1 from PB1/MISO, L2 from PB2/SCK, L3 from PB3. LED ordered pairs (anode, cathode) are D1=(L0,L1), D2=(L1,L0), D3=(L0,L2), D4=(L2,L0), D5=(L0,L3), D6=(L3,L0), D7=(L1,L2), D8=(L2,L1), D9=(L1,L3). All nine pairs differ.

Each selected LED current traverses two 390 ohm resistors. At 5 V and Vf=2 V, current is 3.85 mA. With Vf=1.8 V and both resistors at −1%, the upper bound ignoring GPIO voltage drops is 4.14 mA, below 4.6 mA and the LED's 20 mA continuous rating. At 3.3 V nominal the corresponding current is about 1.67 mA. Single-LED time multiplexing is assumed; inactive GPIOs must be high impedance, with internal pull-ups disabled. Firmware is out of scope.

J1 supplies regulated 3.3–5.0 V: pin 1 VCC, pin 2 GND. C1=100 nF provides local MCU bypassing; C2=4.7 uF provides input bulk storage. A conservative budget of 15 mA MCU plus 4.14 mA LED and 0.5 mA reset pull-up remains well below 100 mA. Use the internal 8 MHz oscillator with factory CKDIV8 (1 MHz) for initial bring-up; do not program external-clock fuses or RSTDISBL.

Reset PB5 remains reset and has a 10 kohm pull-up. PB4 is unused. J2 is the standard 2 × 3 AVR ISP pinout: 1 MISO, 2 VCC, 3 SCK, 4 MOSI, 5 RESET, 6 GND. ISP taps MCU pins *before* the 390 ohm resistors; the matrix therefore cannot directly clamp a programming line. Use a programmer with push-pull drivers capable of the approximately 4 mA matrix load and an ISP clock no faster than 250 kHz at the initial 1 MHz CPU clock. Power from one source only; programmer VCC is target voltage sense unless configured to power the target.

J1 and J2 are hand-soldered after SMT. They remain in the BOM but not the CPL. CPL uses Cartesian Y from the upper-left board corner; negative Y coordinates are intentional. D1–D9 pad 1 is cathode. Package pin 1 and LED cathode markings are present.

Live LCSC snapshots with RoHS descriptions and datasheet URLs, schematic PDF, netlist, checks and fabrication outputs accompany the project. No prototype, brightness measurement or firmware is provided. Current validation status is recorded in evidence/; no claim of a passing check should override its report.

Proposed bring-up (not performed): Start at 3.3 V with a 30 mA limit. Read the AVR signature over ISP at <=250 kHz without changing reset/clock fuses. Load a single-LED walking pattern with exactly one high output, one low output and two high-impedance lines. Check every D1–D9 individually before increasing to 5 V.

Check coverage: native reports retain the tools' default ignored-check lists, including footprint-filter/type checks and selected schematic annotation checks. The zero-error counts refer to the checks actually run; they are not a claim that every possible verification was enabled. Toolkit waived-error counts are zero.
