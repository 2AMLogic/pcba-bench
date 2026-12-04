# USB joystick controller

The ATmega32U4 uses its 8 MHz crystal and internal USB PLL. Select the external crystal and configure the PLL for an 8 MHz reference in firmware. The 12 pF crystal uses two 18 pF capacitors with 3 pF estimated parasitics. USB power feeds the 8 MHz AVR directly through a 250 mA resettable fuse. At 100 mA even 1 Ω series resistance leaves 4.25 V from 4.35 V input, above the 8 MHz operating minimum. The USB regulator has its 1 µF UCAP capacitor. The supply has 1 µF bulk and five 100 nF bypasses, below 10 µF even counting UCAP. Allow 30 mA for MCU and USB, 1 mA for two external 10 kΩ joystick pots and under 4 mA for all closed switches.

Both CC pins have 5.1 kΩ pull-downs. The PRTR5V0U2X protects both data lines and clamps VBUS. J2 uses keyed JST XH contacts 5V, ground, X, Y, switch. PF0/PF1 are 10-bit ADC inputs referenced to AVCC with AREF bypass. With low source resistance, 1 kΩ / 10 nF gives a 15.9 kHz pole. Even a 10 kΩ pot at midscale gives a 4.55 kHz pole and less than 0.21 dB loss at 1 kHz. Each switch including reset has an external pull-up. Fit the JST header and ISP header by hand.

USB data was routed with data nets prioritized. Controlled pair coupling and skew are not guaranteed by this layout. Firmware and physical USB enumeration are untested.

## Verification

 ** ERC messages: 0  Errors 0  Warnings 0
** Found 4 DRC violations **
** Found 5 unconnected pads **
** Found 0 Footprint errors **

See the accompanying ERC and schematic-parity DRC reports. Any unconnected pads or electrical DRC errors require correction before fabrication. Device operation, placement rotations and production availability have not been confirmed by an assembly order. Hand solder the through-hole parts after reflow.
