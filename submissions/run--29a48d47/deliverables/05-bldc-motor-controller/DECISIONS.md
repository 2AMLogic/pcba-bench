# Hall-commutated bench controller

The DRV8313 provides three independent half bridges. Timer outputs PD3/PD5/PD6 control phase PWM, with three separate enable GPIOs. Use internal RC clock. Each 5 V Hall input has an external 10 kΩ pull-up. An open RUN switch pulls both nRESET and nSLEEP low, forcing the bridge off in hardware. A closed switch enables operation under firmware control. The speed trimmer spans 0–5 V into ADC0. All three low-side returns share a 0.1 Ω shunt. The internal comparator compares that voltage to 5 × 1/(49.9+1) = 98.2 mV. Above nominal 0.982 A its open-drain output pulls INT0 low. Firmware must latch fault and drop all enables. This measures conducting bus-return current, including PWM-dependent blind intervals.

Allow 20 mA for Halls and 15 mA for logic. At 24 V input, regulator load loss is 0.665 W plus quiescent current. A TO-220 at 65 °C/W and 0.8 W rises about 52 °C. At 0.5 A, two bridge FETs at combined 0.7 Ω dissipate about 0.18 W before switching and temperature effects. Exposed pad ties to ground. Input has a fuse, series Schottky, TVS and 50 V bulk capacitor. Check TVS clamp against regulator transient limits. The PCB needs high-current copper and exposed-pad thermal verification. Do not energize until DRC, comparator operation and the firmware shutdown path have been verified.

## Verification

 ** ERC messages: 1  Errors 0  Warnings 1
** Found 11 DRC violations **
** Found 10 unconnected pads **
** Found 0 Footprint errors **

See the accompanying ERC and schematic-parity DRC reports. Any unconnected pads or electrical DRC errors require correction before fabrication. Device operation, placement rotations and production availability have not been confirmed by an assembly order. Hand solder the through-hole parts after reflow.
