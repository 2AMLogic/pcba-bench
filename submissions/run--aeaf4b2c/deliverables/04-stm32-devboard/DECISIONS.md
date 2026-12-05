# STM32 development board — run--aeaf4b2c

60 x 40 mm, two-layer FR4, 1 oz copper. U1 STM32F103C8T6, LQFP48.
All VDD pins (24,36,48), VDDA (9), VBAT (1) have separate 100 nF capacitors.
All VSS pins and VSSA are grounded. VBAT is tied to 3.3 V; no battery.
BOOT0 and PB2/BOOT1 have 10 kohm pull-downs for internal-flash boot.
NRST has 10 kohm to 3.3 V and 100 nF to ground, and goes to SWD.
PC13 sinks the red user LED through 1 kohm: about 1.3 mA at Vf=2 V.
Keep PC13 drive speed low, per ST's low-current pin guidance.

8 MHz crystal X3S008000BK1H-U (C254258), CL=20 pF, with 36 pF C0G loads:
CL=36*36/(36+36)+2 pF estimated stray=20 pF. Ground the crystal case pads.
Firmware selects HSE and PLL x9 for 72 MHz. Frequency/stray assumptions need
bring-up verification. USB is power only; D+/D-/ID are intentionally NC.
Molex 1050170001 Micro-B connector (C136000) is at the top board edge.

LD1117S33TR SOT223 regulator provides 3.3 V, >=300 mA. 10 uF input and
22 uF 10 V tantalum output are chosen for stability (ST specifies >=10 uF).
Worst-case full-load loss at 5.5 V is (5.5-3.3)*0.3=0.66 W plus regulator
quiescent loss. Copper spreading is required; target effective thetaJA <=90 C/W
at 30 C ambient gives Tj below about 95 C. Final PCB thermal copper and any
remaining thermal limitations are described in STATUS.md. The 300 mA is total
regulated load capability; only a small fraction is consumed by this minimal MCU
board. Supply from a USB source that permits the requested current; this power-only
board does not enumerate or negotiate a USB current entitlement.

SWD edge header: 1 3V3 sense, 2 SWDIO/PA13, 3 GND, 4 SWCLK/PA14,
5 NRST, 6 SWO/PB3. Header is hand-soldered; SMT assembly uses CPL.
Nominal regulation/ripple is a design target supported by the regulator and
bypassing, not a measured result. Firmware and measured performance are out of scope.
Final validation and admitted limitations are in STATUS.md and evidence/.

Final native evidence: ERC errors 0, DRC errors including opens 0, open connections 0. Toolkit errors 46. Pad-net assignment mismatches 0. See reports for locations.
