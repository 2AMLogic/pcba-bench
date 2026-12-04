# SDR SDRAM bench vehicle

The F429 FMC drives a 4-bank × 4096-row × 256-column × 16-bit SDRAM (8 MiB). Configure bank 1, 12 row bits, 8 column bits, CAS 3. Use the internal 16 MHz HSI, PLLM=16, PLLN=192, PLLP=2, HCLK=96 MHz, FMC SDCLK=HCLK/2=48 MHz. At 20.83 ns per cycle, conservative command settings include tRCD=2, tRP=2, tRAS=3, tRC=4 and tXSR=4 cycles. Issue the datasheet initialization sequence and refresh at ≤15.625 µs. Boot pins are pulled low, POR enabled, SWD and USART1 broken out. PB0/PB1 drive pass/fail indicators.

At 230 mA and 5.25 V input LDO dissipation is 0.45 W plus ground current. At 30 °C ambient and 90 °C/W estimate Tj≈73 °C. Current consumption at the proposed duty cycle is unverified. Inner planes are GND and VDD. Each memory rail and MCU supply has local bypass. Bus routing is incomplete: length grouping, impedance, clock spacing, separation and timing have not been verified. Do not release for fabrication.

## Verification

 ** ERC messages: 0  Errors 0  Warnings 0
** Found 22 DRC violations **
** Found 11 unconnected pads **
** Found 0 Footprint errors **

See the accompanying ERC and schematic-parity DRC reports. Any unconnected pads or electrical DRC errors require correction before fabrication. Device operation, placement rotations and production availability have not been confirmed by an assembly order. Hand solder the through-hole parts after reflow.
