# Four-channel simultaneous acquisition

Use the micro-USB jack on the Raspberry Pi Pico module as both the data and sole power connection. Install male 2.54 mm 1×20 strips onto the bare Pico and hand-solder it onto the carrier, or use matching sockets. The Pico 3.3 V output supplies DVDD and the oscillator. AP2112 provides a dedicated AVDD rail from Pico USB VBUS. AGND and DGND meet the shared continuous reference plane.

Use gain 1 and 8.192 MHz CLKIN. The modulator runs at fCLKIN/2 and OSR 512 gives 8 kSPS. A 24-bit frame can include the response/status, four channels and CRC (144 bits). At 8 kframes/s it needs 1.152 Mbit/s. 4 MHz SPI clocks a frame in 36 µs of the 125 µs sample interval. Four 24-bit samples stream over full-speed USB at 96 kB/s before framing.

Use ground-referenced DC-coupled sources up to 100 Ω per leg, with each lead between 0.5–2.8 V, differential input within ±1.0 V, and common mode within 1.0–2.3 V subject to the individual lead bounds. Sources establish common mode. Each leg uses 1 kΩ and 47 nF, giving roughly 3.39 kHz nominal and ≤52 µs time constant with the assumed source resistance. Six time constants are approximately 310 µs. Allow longer settling after full-scale steps when precision matters. The ADC 330 kΩ input impedance and clamp leakage introduce gain and offset errors. BAT54S worst-case µA leakage can produce mV-scale error. Apply calibration if required. The TVS handles connector transients and the series resistors and rail diodes limit residual current. R11 preloads AVDD by 10 mA to absorb a limited DC clamp current budget. Continuous multi-input overvoltage and clamping margins have not been qualified. Output word width is 24 bits and measured accuracy is unknown.

Sources: [ADS131M04](https://www.ti.com/lit/ds/symlink/ads131m04.pdf), [Pico](https://datasheet.lcsc.com/lcsc/2309061756_Raspberry-Pi-PICO_C7203002.pdf), [oscillator](https://www.lcsc.com/product-detail/C252332.html).

## KiCad verification

The final board check reports 0 layout findings, 0 unconnected items and 0 schematic-to-PCB parity findings. See the supplied ERC and DRC reports. The BOM entries U1-H1 and U1-H2 are hand-installed header strips for the Pico footprint. The RC parts are ±1% resistors and ±10% capacitors.
