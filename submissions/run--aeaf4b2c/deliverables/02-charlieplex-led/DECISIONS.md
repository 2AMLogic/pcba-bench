# Charlieplex display — run--aeaf4b2c

50 x 55 mm, two-layer, ordinary through vias, 0.2 mm minimum track and
clearance. Nine red 0603 KT-0603R LEDs (C2286) form an exact 3 x 3 grid
at 12 mm horizontal / 9 mm vertical pitch. All parts are on top.

U1 is ATTINY85-20SU in SOIC-8, LCSC C31540447. Operate its internal RC
clock at 1 MHz (factory CKDIV8 setting) or configure 8 MHz; both work at
3.3–5.0 V. Do not disable RESET or enable an external-clock fuse.
VCC and GND have 100 nF local bypass plus 1 uF at input. RESET has a 10 kohm
pull-up and is connected to ISP. PB4 is unused; RESET/PB5 stays RESET.

Four GPIOs drive four equal 390 ohm 1% resistors: A=PB0, B=PB1, C=PB2,
D=PB3. Each lit LED sees two resistors in series. At Vf=2 V and 5 V:
I=(5-2)/(2*390)=3.85 mA. With Vf=1.8 V and -1% resistors,
Imax=3.2/(2*386.1)=4.14 mA, below 4.6 mA and the LED's 20 mA rating.
Use one LED at a time, one source, one sink, other two pins high impedance;
blank between slots. Budget <20 mA with one LED lit and no external loads,
well below 100 mA. Lower voltage reduces brightness without compromising logic.

Unique (anode,cathode) pairs: D1=(A,B), D2=(B,A), D3=(A,C),
D4=(C,A), D5=(A,D), D6=(D,A), D7=(B,C), D8=(C,B), D9=(B,D).

J2 uses standard AVR ISP: 1 PB1/MISO, 2 VCC, 3 PB2/SCK, 4 PB0/MOSI,
5 RESET, 6 GND. The programmer connects directly to MCU pins, upstream of
matrix series resistors. Matrix currents during ISP are limited through two
390 ohm resistors; use a programmer capable of driving a 15 mA per-line logic load,
matching target voltage and ISP clock <=125 kHz for factory 1 MHz CPU.
Target power comes from J1 or a programmer configured to supply it, never two
conflicting sources. Headers C124375 and C65114 are through-hole, hand-fit.
All SMT parts are listed in CPL. Firmware is out of scope.

Live catalog confirmed the selected LEDs, resistors, bypass capacitors and MCU.
Part evidence is included with final outputs. Validation reports are in evidence/;
STATUS.md records final results. No measured hardware validation was performed.

Final native evidence: ERC errors 0, DRC errors including opens 0, open connections 0. Toolkit errors 0. Pad-net assignment mismatches 0. See reports for locations.
