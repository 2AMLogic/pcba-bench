# STM32F103C8 development board — run--ca689a46

60 x 40 mm, two layers, 1.6 mm FR4, 1 oz copper, >=0.15 mm trace and clearance. USB-C powers the board; CC1 and CC2 each have independent 5.1k pull-downs. USB data and SBU pins intentionally unused. USB shell is grounded. HRO TYPE-C-31-M-12 footprint matches the specified catalog part, including through-hole shell anchors; solder anchors during connector assembly. J2 is a hand-soldered 2.54 mm six-pin header, omitted from CPL.

STM32F103C8T6 has VBAT, VDDA and all three VDD pins on 3.3 V, and VSSA plus all three VSS pins on ground. Five separate 100 nF bypass capacitors are placed around the MCU, with 4.7 uF bulk. VBAT has no independent battery. BOOT0 and PB2/BOOT1 have 10k pull-downs, so internal flash is the default. NRST has 10k pull-up and 100 nF capacitor and is routed to the debugger. Unused GPIOs are explicitly NC.

Y1 is CTS ATS08ASM-1E 8 MHz, 20 pF load. Equal 33 pF C0G load capacitors give 16.5 pF series load; allowing 3.5 pF for pins/PCB gives nominal 20 pF. HSE x9 PLL supports 72 MHz; firmware must configure it. Crystal startup and exact load should be verified on first articles; no measured clock accuracy is claimed. PC13 sinks the red LED through 1k, giving approximately (3.3-2.0)/1000=1.3 mA, within the restricted PC13 drive budget.

J2 pinout: 1 target 3.3 V, 2 SWDIO/PA13, 3 GND, 4 SWCLK/PA14, 5 NRST, 6 SWO/PB3. J2 is at the right board edge. Target voltage is a sense pin; do not drive the board from the programmer.

TI TLV1117LV33DCYR is used with the standard 1117 pin mapping (1 GND, 2 and tab OUT, 3 IN). It supports 1 A, operates with 2–5.5 V input and is stable with ceramic output capacitance >=1 uF. Input is 4.7 uF, output 10 uF plus MCU bulk and bypassing, giving derating margin. At 4.5 V input, headroom is 1.2 V, above its full-load dropout. At 5.5 V and 300 mA, Pd=(5.5-3.3)*0.3=0.66 W. A dedicated 98 mm2 copper region on each face, directly connected to the output tab and eight thermal vias, spreads heat. With conservative estimated effective thetaJA=100 C/W, rise is 66 C, giving 96 C junction at 30 C ambient, below 125 C rated operation. Thermal estimate depends on airflow and PCB mounting; full-load thermal verification remains a first-article test. Rated output accuracy fits +/-5%. This LDO produces no switching ripple; <=100 mVpp is a design target under a reasonably clean USB source, not a measurement claim.

Use a USB power source that permits 500 mA; this power-only board does not enumerate to request legacy USB current. MCU normally draws much less than 300 mA; 300 mA is the regulator capability, not a required idle load.

Sources: [ST MCU datasheet](https://www.st.com/resource/en/datasheet/stm32f103c8.pdf), [TI regulator datasheet](https://www.ti.com/lit/ds/symlink/tlv1117lv.pdf), [crystal catalog](https://www.lcsc.com/product-detail/C487700.html), [USB connector](https://www.lcsc.com/product-detail/C165948.html), [MCU catalog](https://www.lcsc.com/product-detail/C8734.html), [LDO catalog](https://www.lcsc.com/product-detail/C15578.html). All BOM items carry LCSC codes; live order-time stock and substitutions are not guaranteed.

CPL uses lower-left board origin, mm, positive Y up, top-side rotations. Fab Gerbers and drills regenerated from the delivered board. See exact ERC, DRC and schematic parity results in evidence/. No hardware tested and no firmware included.

Router failures: []

The local USB footprint moves the stock edge-crossing silkscreen onto F.Fab; connector pads and mechanical geometry are unchanged. C19666 is Samsung CL10A475KO8NNNC,4.7uF16V X5R10%, used only on5V/3.3V rails.
