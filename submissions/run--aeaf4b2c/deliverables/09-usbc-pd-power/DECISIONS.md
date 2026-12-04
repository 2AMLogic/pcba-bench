# Standalone USB-C PD supply — run--aeaf4b2c

80 x 80 mm, four-layer, ordinary plated through vias. Native factory-default
STUSB4500QTR profiles are used, without NVM reprogramming: 5 V / 1.5 A,
15 V / 1.5 A, 20 V / 1 A. The controller autonomously requests the highest
compatible profile. This is documented in STUSB4500 datasheet Rev 8, Table 16:
https://www.st.com/resource/en/datasheet/stusb4500.pdf. No host or firmware is
needed for normal conversion. Factory-programmed parts must retain these defaults.

CC1DB/CC2DB are joined to their CC pins for dead-battery Rd operation; no
parallel external 5.1 kohm resistors are fitted. VDD comes from fused VBUS,
VSYS is grounded, and VREG1V2/VREG2V7 each get 1 uF local bypass.
Reset is pulled low. VBUS_VS_DISCH senses VBUS through a 1 kohm / 1 W resistor,
limiting worst-case 21 V discharge to 21 mA, below ST's 50 mA maximum.

Table 4's default configuration 2 makes POWER_OK2 low only for a negotiated
PDO2 and POWER_OK3 low only for PDO3, after PS_READY. These open-drain outputs
are joined at a 3.3 V pull-up, safely within the low-voltage POWER_OK3 rating.
An MMBT3906/MMBT3904 level translator then turns on AO3401A's input PMOS only
when either higher-voltage contract is valid. Its gate-source voltage is clamped
by a 10 V zener, within the MOSFET's +/-12 V limit. With neither contract the
PMOS gate returns to source and disconnects the converter. VBUS_EN_SNK's default
attach-only behavior is deliberately not used to connect the converter at 5 V.

The buck has a second independent EN UVLO: 100 kohm / 20 kohm divider from
VIN_SW. Nominal 1.2 V EN threshold gives ~7.2 V turn-on, and at 5 V EN would
be 0.833 V, below enable threshold. Thus ordinary 5 V USB cannot produce output.

TPS54302DDCR is synchronous, 3 A class, 4.5–28 V input. A 20 V contract with
+5% tolerance is 21 V, below 28 V. Feedback 73.2 kohm / 10 kohm with nominal
0.596 V reference gives 4.959 V; this is the nominal 5 V target. Feedback senses
the output after the shunt to compensate its DC drop. 10 uH TDK SLF12565T
(4.8 A thermal / 5 A saturation catalog ratings), 400 kHz: at Vin=21 V,
DeltaIL ~0.95 A p-p, peak ~3.48 A at 3 A output. Two 10 uF / 50 V input
capacitors and two 22 uF / 16 V X7R output capacitors provide DC-bias margin.
Actual effective capacitance and loop/thermal behavior need bench validation.
Inductor DCR ~20.2 milliohm gives ~0.18 W at 3 A. A 20 V / 1 A contract
supports 15 W output at efficiency above 75%; the design targets >85%.

INA226 measures a 10 milliohm / 1 W output shunt: 30 mV, 90 mW at 3 A.
INA226 uses separate sense traces to the shunt lands; inspect the final PCB for
Kelvin routing and the distinction from the wide power connections. Address 0x40;
STUSB4500 address 0x28. Telemetry header: 1 GND, 2 SCL, 3 SDA, 4 3V3 sense,
5 PD ALERT, 6 monitor ALERT. Pull-ups are to on-board 3.3 V. The header's
3.3 V pin is observation only, not an external load supply. An external host
must not drive bus signals while this board is unpowered without isolating them.

TLV76033 (custom symbol verified against TI DBZ pinout: 1 OUT, 2 IN, 3 GND)
runs from VBUS, rated to 30 V. Budget its total load+ground current <=10 mA:
at 21 V loss <=0.177 W, thetaJA 275 C/W implies <=49 C rise, about 79 C at
30 C ambient. Both monitor and pull-ups have local bypassing. PD's high-voltage
supply uses VBUS directly, reducing 3.3 V dissipation. Input has a 2 A / 32 V fuse.
The 3 A rated C124375 output header and telemetry header are hand fitted.

Final PCB current paths, switching-loop quality, source agreement and all known
validation/routing gaps are listed in STATUS.md and evidence/. No measured
ripple, transient, efficiency or temperature claims are made. This is a 3 A design
target; any outstanding layout findings must be resolved before using that load.

Final outcome: routing remains incomplete. Do not order this as a functioning
3 A power supply. The saved PCB still has open connections, and power paths
have not all been expanded to 3 A copper widths or fitted with via arrays.
The switching loop and shunt sense routing have not passed final layout review.
The Gerbers/BOM/CPL describe the actual incomplete saved PCB; the calculations
above describe the intended circuit and are not a claim of achieved performance.

Final native evidence: ERC errors 0, DRC errors including opens 55, open connections 55. Toolkit errors 27. Pad-net assignment mismatches 0. See reports for locations.
