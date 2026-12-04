# USB joystick controller — run--aeaf4b2c

80 x 60 mm, four-layer board with adjacent continuous In1 ground reference.
ATMEGA32U4-AU uses its native USB device interface and an external 8 MHz
CL=20 pF crystal with 36 pF loads (18 pF series + about 2 pF stray).
Configure fuses for the external crystal, no CPU divide, and firmware PLL for
8 MHz input / 48 MHz USB clock. 8 MHz operation is valid down to 2.7 V;
the 16 MHz / 4.5 V operating restriction is avoided. Firmware is out of scope.
ISP uses the standard six-pin AVR pinout; RESET is pulled up 10 kohm.
HWB has a 10 kohm pull-down; choose boot/HWBE fuses for the intended firmware.

USB-C HRO TYPE-C-31-M-12, with both orientations' data contacts connected,
independent CC1/CC2 5.1 kohm pull-downs, 22 ohm data series resistors,
USBLC6-2SC6 data ESD protection and an SMF5.0A VBUS clamp. A 500 mA hold
resettable PTC is in series with VBUS; it provides fault protection but does
not establish a USB current entitlement. USB VBUS is the sole supply.
All MCU VCC, UVCC, AVCC and ground pins are connected; UCAP has 1 uF.
AVCC is fed through a ferrite and locally bypassed. AREF has 100 nF to ground;
firmware selects AVCC reference, and must not enable an external-reference mode.

Conservative operating budget: MCU + USB 45 mA, five button pulls <=2.5 mA,
two external joystick pots >=10 kohm each <=1 mA, protection/leakage <1 mA:
less than 50 mA typical-design budget, with margin below 100 mA. At 4.35 V
and 50 mA, the PTC's 0.7 ohm upper post-trip resistance estimate loses 35 mV,
leaving 4.315 V, comfortably above the MCU's 8 MHz minimum. Total direct
VBUS/VCC capacitance is approximately 5.5 uF plus 0.2 uF through the analog
ferrite; UCAP's 1 uF is behind the internal USB regulator. All remain below
10 uF even if UCAP is conservatively included. No external capacitance should
be added by the joystick module beyond this budget without reassessment.

Keyed XH 5-pin connector, 2.50 mm pitch: 1 fused VCC (nominal 5 V), 2 GND,
3 X, 4 Y, 5 switch-to-ground. Each axis feeds a 1 kohm / 47 nF low-pass
into a 10-bit ADC input (PF0/ADC0, PF1/ADC1). fc=3386 Hz, gain at 1 kHz
~0.959. Use ADC clock 125 kHz and allow input settling when multiplexing.
Pots run from the same VCC as ADC reference, preserving ratiometric full scale.
Four tactile switches use separate PD0..PD3 GPIOs with 10 kohm external pulls;
joystick switch uses PE6 with its own pull-up. A fifth tactile switch resets.

Through-hole XH connector and ISP header are hand soldered; all SMT parts are
in CPL. Final layout, USB-pair verification and any admitted gaps are recorded
in STATUS.md and evidence/. No USB compliance or measured noise claims.

Final layout caveat: native ERC and DRC are clean, but the coupled-pair router
could not complete its coupled-route search and the remaining USB links were
completed as ordinary traces. Coupling/length matching is not claimed as verified;
this is an outstanding R11/layout gap despite electrical connectivity. See the
saved copper and toolkit report. No USB compliance or measured function is claimed.

Final native evidence: ERC errors 0, DRC errors including opens 0, open connections 0. Toolkit errors 48. Pad-net assignment mismatches 0. See reports for locations.
