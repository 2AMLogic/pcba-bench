# Four-channel simultaneous acquisition

The ADS131M04 uses an 8.192 MHz oscillator. Configure high-resolution mode and OSR 512 for 8 kSPS (8.192 MHz / 2 / 512). At 24-bit words a six-word frame including status and CRC is 144 bits, or 1.152 Mbit/s. Use SPI0 at 4 MHz and service DRDY on GPIO6. GPIO7 drives active-low SYNC/RESET. GPIO2–5 provide SCLK, DIN, DOUT and CS. Pico USB handles native full-speed streaming. Use its USB port as the sole power input. Hand fit pin headers on the Pico and two 20-position 2.54 mm sockets on the carrier. These mechanical header strips are additional assembly materials.

At PGA gain one, specify ±1 V differential centered on 1.65 V, each leg 1.15–2.15 V for balanced signals. Use a DC-coupled, externally biased source of ≤100 Ω per leg with a common ground to the USB host. Each connector is P then N. A 1 kΩ resistor on each leg limits fault current into BAT54S rail clamps. Restrict accidental continuous overdrive to ±5 V on one input, with board powered. The LDO cannot sink fault current. Positive injection must stay below the AVDD load, or an external clamp is required. The Schottky clamps protect against small transients; system-level IEC immunity has not been tested. Differential 10 nF plus paired 1 nF shunt capacitors give an approximate 7.6 kHz differential pole with a low-impedance source. Matched nominal networks have ordinary capacitor tolerances. Schottky leakage mismatch can produce millivolt offset through 1 kΩ at temperature. Input RC settling to 0.1% takes about 145 µs after a full-scale step. Do not interpret the 24-bit output as 24-bit accuracy.

The converter analog rail comes from a dedicated low-noise regulator off USB VBUS. The Pico supplies the digital rail. Inputs enter at left, the ADC faces them, and the oscillator and Pico are on the digital side.

## Verification

 ** ERC messages: 1  Errors 1  Warnings 0
** Found 0 DRC violations **
** Found 0 unconnected pads **
** Found 0 Footprint errors **

See the accompanying ERC and schematic-parity DRC reports. Any unconnected pads or electrical DRC errors require correction before fabrication. Device operation, placement rotations and production availability have not been confirmed by an assembly order. Hand solder the through-hole parts after reflow.

The sole ERC error is the Pico library classifying its ground and analog ground as separate power outputs. Both are intentionally on the common ground plane. DRC including schematic parity is clean.
