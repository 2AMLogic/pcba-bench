# STM32F103 development board

USB-C provides power in either orientation. CC1 and CC2 each have 5.1 kΩ to ground. The AMS1117-3.3 SOT-223 uses 10 µF input and a 22 µF tantalum output for stability. At 5.5 V and 300 mA dissipation is 0.66 W plus quiescent loss. Allow 0.70 W. At 40 °C ambient a junction-to-ambient thermal resistance below 121 °C/W is required for a 125 °C junction limit. Top-side 3.3 V copper spreads heat from the tab. A bench thermal and ripple test under 300 mA load is outstanding. The available headroom at 4.5 V input is 1.2 V.

The 8 MHz, 12 pF crystal uses 18 pF on each side assuming 3 pF effective stray capacitance. Configure HSE PLL ×9 for 72 MHz. BOOT0 and PB2 have external pull-downs. VBAT and VDDA use 3.3 V, and each supply ball/pin has its own 100 nF capacitor. PA5 sources the user LED through 470 Ω. J2 exposes 3V3, DIO, ground, clock, reset and SWO, in pin order.

## Verification

 ** ERC messages: 0  Errors 0  Warnings 0
** Found 0 DRC violations **
** Found 0 unconnected pads **
** Found 0 Footprint errors **

See the accompanying ERC and schematic-parity DRC reports. Any unconnected pads or electrical DRC errors require correction before fabrication. Device operation, placement rotations and production availability have not been confirmed by an assembly order. Hand solder the through-hole parts after reflow.
