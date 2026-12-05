# Four-channel simultaneous acquisition — run--aeaf4b2c

110 x 80 mm, four layers. In1 is the common ground plane; analog and digital
ground pins join this plane without a split. Inputs/filtering occupy the left
region, ADS131M04 is central, and MCU/USB are to the right. Every supply is
derived from the USB Micro-B input; input headers carry analog signals and
ground only. Headers and SWD are hand fitted. All other parts are SMT.

The STM32F103C8T6 circuitry is reused from the development board designed in
this run. It has its own 8 MHz crystal, 72 MHz PLL and 48 MHz USB clock plan.
USB D+/D- are now connected, with 22 ohm series resistors and 1.5 kohm D+
pull-up. Firmware must implement USB streaming; no firmware is supplied.
SWD remains available. MCU and ADC digital supply use LD1117 3.3 V; ADC AVDD
uses its own LP5907MFX-3.3/NOPB low-noise regulator from USB VBUS, with input
and output bypass. ADS AVDD/DVDD each get local 1 uF; CAP has the datasheet's
220 nF to ground and is not shorted to the 3.3 V supply.

ADS131M04IPWR samples all four differential channels simultaneously.
Source: https://www.ti.com/lit/ds/symlink/ads131m04.pdf, TSSOP Table 5-1 pin map.
A dedicated 8 MHz CMOS oscillator supplies CLKIN. Configure high-resolution
mode and OSR=256: fMOD=8 MHz/2=4 MHz; sample rate=15.625 kSPS/channel,
above 8 kSPS. Default decimation settings are not assumed. SPI uses PA5=SCLK,
PA7=DIN, PA6=DOUT, PA4=CS; PB0=DRDY, PB1=SYNC/RESET. Firmware can reset,
read identity/status, configure and read back registers, and receive data frames.
At six 24-bit words/frame, 15.625 kframes/s needs 2.25 Mbit/s; choose 6 MHz
SPI (18 MHz peripheral /3 is not an available STM32 divider; use 9 MHz SPI
from 72 MHz APB2 /8, or 4.5 MHz /16). Either 9 or 4.5 MHz covers the frame
budget. USB full-speed bulk bandwidth is adequate for ~188 kbyte/s of channel
data plus framing, subject to implementation. No claim of 24-bit accuracy.

Supported nominal input domain at gain=1: common mode 1.65 V +/-0.10 V,
differential +/-0.5 V (each leg remains between ~1.30 and 2.00 V).
This stays inside the datasheet's AGND-1.3 V to AVDD common-mode window and
+/-1.2 V differential full-scale. Inputs are intended for low-impedance,
USB-powered bench sources (<=100 ohm source impedance) with no signals
applied while the board is unpowered. Each input connector is P, N, GND.

Each leg uses the same 1 kohm 1% series resistor, 47 nF 10% X7R shunt
capacitor and 1 Mohm bias to the filtered AVDD/2 node. Nominal fc=3386 Hz;
the analog bandwidth of interest is DC–500 Hz. Equal nominal values and
part numbers are used on all eight legs; capacitors are not selected or
trimmed, so RC corner matching is limited by their 10% tolerance. The ADC's
digital filtering provides further rejection. High source impedances add settling
error; allow several RC time constants after a step or a gain/rate change.

Each channel has USBLC6-2SC6 coarse ESD steering at its connector, referenced
to AVDD/GND, and each filtered ADC leg has BAT54S rail clamps behind its 1 kohm
resistor. Leakage can produce microvolt-to-millivolt offset errors; these parts
are protection choices, not a metrology-grade zero-leakage claim. Protection
is intended for incidental +/-5 V, current-limited bench faults with USB power
present. Positive clamp current injects AVDD; its normal ADC load can absorb
one modest fault, but simultaneous sustained positive faults on several legs
can lift AVDD because the regulator cannot sink current. That is an admitted
protection limitation requiring a shunt clamp or stronger input limiting before
unrestricted field use. ESD compliance and settling/noise are not measured.

Final native and toolkit checks, all open nets, and layout shortcomings are
recorded in STATUS.md and evidence/. The design is not represented as ready
for manufacture if the final reports still show electrical/layout errors.

Final outcome: routing remains incomplete. Native DRC findings and the remaining
open nets are authoritative in evidence/drc.rpt. This package is a design attempt,
not a working or fabrication-ready acquisition board. USB input capacitance is
about 11 uF nominal before regulator effects, slightly above the usual 10 uF USB
2.0 inrush guideline, and needs correction or an inrush limiter before release.

Final native evidence: ERC errors 0, DRC errors including opens 127, open connections 117. Toolkit errors 84. Pad-net assignment mismatches 0. See reports for locations.
