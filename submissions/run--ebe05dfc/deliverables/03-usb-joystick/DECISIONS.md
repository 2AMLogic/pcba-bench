# USB-C joystick — run--ebe05dfc

80 × 60 mm, four layers. ATmega32U4-AU provides native USB full-speed and a 10-bit ADC. It runs from an external 8 MHz crystal (12 pF load, two 18 pF C0G capacitors, approximately 3 pF stray assumption). This clock supports USB PLL operation while leaving voltage margin at the low end of USB VBUS. Firmware must select the external crystal, configure the PLL for the 8 MHz input, enable the USB regulator, and implement HID; no firmware or descriptors are included.

J1 is USB-C with separate 5.1 kohm CC1 and CC2 pull-downs; both D+ and both D− contacts connect. SBU pins are unused. USBLC6-2SC6 protects both data lines and VBUS. A 250 mA hold/500 mA trip resettable 24 V PTC protects the VBUS path. Its catalog maximum initial resistance is 2.5 ohm. At a conservative 50 mA working budget, its drop is 0.125 V; 4.35 V at the connector therefore leaves about 4.225 V, comfortably above the MCU's 8 MHz voltage requirement. Reserve 35 mA for MCU/USB, 2 mA for two 5 kohm-or-higher joystick pots, 3 mA for closed switch pulls and margin to 50 mA. The 100 mA requirement is not a fuse trip setting.

Direct VBUS capacitance, including after the PTC, is 1 uF bulk + five 100 nF MCU supply bypasses + 100 nF ESD bypass = 1.6 uF. UCAP has a separate 1 uF internal-regulator output capacitor, and AREF has 100 nF. Even conservatively including those and the two 10 nF filters gives only 2.72 uF, below 10 uF.

J2 is keyed JST XH, pin order 1=protected USB 5 V, 2=GND, 3=X, 4=Y, 5=switch to GND. X reaches PF0/ADC0 and Y reaches PF1/ADC1 through separate 1 kohm/10 nF filters. Nominal unloaded fc=15.9 kHz; with a 10 kohm potentiometer at mid-travel (2.5 kohm source resistance), fc≈4.55 kHz, about 0.2 dB attenuation at 1 kHz. Firmware must allow sufficient ADC acquisition time and can oversample/filter further. Analog circuitry is to the right of the MCU, away from USB and the crystal, above a continuous ground plane.

Four tactile buttons use separate PD0–PD3 GPIOs and external 10 kohm pull-ups. The joystick switch uses PD4 with its own pull-up. Reset has a 10 kohm pull-up and manual button; HWB is pulled high. J3 is standard AVR ISP: 1=MISO/PB3, 2=VCC, 3=SCK/PB1, 4=MOSI/PB2, 5=RESET, 6=GND. Use one power source, with programmer VCC as target sense when USB powers the board. J2 and J3 are hand-soldered; switches and all ICs/passives are SMT.

The USB common run after the ESD device is a coupled 0.15 mm trace/0.15 mm gap pair. Its component-to-component path is symmetric except staggered series resistor positions; calculated copper-plus-series-footprint path mismatch is approximately 0.013 mm. Connector orientation fanouts include short via branches and are not represented by that common-run skew number. Longest connector-to-MCU path is below 50 mm. No USB compliance or impedance measurement is claimed.

BOM and CPL include fitted parts; CPL contains SMT only. Input connector pin 1, USB orientation, MCU pin 1 and switch locations are shown in the artwork. Catalog snapshots record part identity, stock and RoHS declarations. Known limitations: firmware and physical validation absent. Final ERC/DRC and manufacturer-check findings are retained in evidence/; any remaining findings are not waived by this document.

Final validation: native KiCad ERC reports zero errors and zero warnings. Native PCB DRC reports zero copper/connectivity errors and zero unconnected pads. Three native warnings identify library-footprint graphic changes (USB shell silkscreen and 0402 resistor silkscreen moved to fabrication). Schematic/PCB synchronization passes. The independent kct JLCPCB check reports **28 errors and 100 warnings**, with the complete evidence retained in evidence/kct-check.json. This is **not a fully passing fabrication release**. Unresolved toolkit findings are listed below; native DRC passing does not waive these manufacturing concerns.

- physical_copper_gap: 3 findings.
- mask_to_copper: 24 findings.
- tht_smd_spacing: 1 findings.

The mask-to-copper findings concern routing through solder-mask openings on the same net; some report very small exposed areas. Their severity is preserved, not silently dismissed. The physical-copper-gap findings concern close boundaries on the same net. The through-hole/SMT assembly-spacing finding also remains unresolved. See the report for exact coordinates.

Assembly: populate the BOM values; the CPL contains only SMT placements. All through-hole headers/connectors are fitted manually after SMT reflow. CPL positions are millimetres relative to the board origin, with Cartesian negative Y below the upper edge. Verify pin-1 and cathode orientation in the assembler preview. The BOM uses one line per reference and gives an LCSC code on every component line.

Proposed bring-up (not performed): First resolve the retained toolkit manufacturing findings. Verify USB VBUS/PTC continuity and absence of shorts before attaching a host. Use ISP to identify the AVR and set the external 8 MHz clock correctly. With suitable firmware, verify enumeration in both USB-C orientations, all five switch inputs, both analog axes, and current below 100 mA including the external joystick.

Check coverage: native reports retain the tools' default ignored-check lists, including footprint-filter/type checks and selected schematic annotation checks. The zero-error counts refer to the checks actually run; they are not a claim that every possible verification was enabled. Toolkit waived-error counts are zero.
