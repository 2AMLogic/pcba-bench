# USB joystick controller — run--ca689a46

80 x 60 mm, four copper layers, 1.6 mm FR4, ordinary through vias, 0.15 mm minimum trace/clearance. In1 is a continuous ground plane; In2 carries auxiliary routing. USB is at the top edge; joystick analog circuitry is left of the MCU, separated from USB. Four buttons are on the bottom edge; a separate reset button is top-right. JST XH 5-pin keyed joystick header: 1 protected USB 5 V, 2 GND, 3 X wiper, 4 Y wiper, 5 switch to ground. J2 and SWD J3 are hand soldered and excluded from CPL.

STM32F103C8T6 supplies native full-speed USB and 12-bit ADC. External 8 MHz CTS ATS08ASM-1E crystal, CL20 pF, with two 33 pF C0G loads and estimated 3.5 pF stray gives 20 pF effective load. Firmware uses 72 MHz PLL and USB divide-by-1.5 to obtain 48 MHz; oscillator accuracy is suitable for USB FS. Configure PA11/12 as USB; MCU-side D+ has 1.5k pull-up to 3.3 V and both data lines have 22 ohm series resistors. USB-C A/B D contacts are joined for both orientations and independent CC pull-downs are 5.1k. USBLC6-2SC6 protects both data lines and VBUS, placed close to the receptacle.

Littelfuse 1206L050YR PTC provides resettable overcurrent protection (500 mA hold, 1 A trip; it is not a precise 100 mA current limiter). Normal current budget: MCU <=60 mA at 72 MHz for this workload, joystick two >=10k potentiometers <=1.1 mA total at 5.5 V, pull-ups/dividers <=3 mA, LDO/ESD overhead <1 mA; reserve total 75 mA. Firmware must enforce USB suspend behavior and avoid excessive GPIO loads. At 4.35 V connector and 0.7 ohm maximum post-trip PTC resistance, 75 mA drop is 53 mV, leaving 4.297 V at LDO, well above 3.3 V plus dropout. Input capacitance is 4.7 uF on protected VBUS; no other bulk is directly on VBUS, below 10 uF. External joystick must not add significant VBUS capacitance.

TI TLV1117LV33 supplies 3.3 V; 10 uF output and five 100 nF local MCU bypass capacitors satisfy ceramic stability. Estimated normal LDO dissipation <=(5.5-3.3)*0.075=0.165 W. All MCU power/ground pins including backup and analog supplies are connected. BOOT0/PB2 pulled down; NRST pulled up and bypassed. SWD J3 pinout: 1 3V3 sense, 2 SWDIO, 3 GND, 4 SWCLK, 5 NRST, 6 SWO.

Each axis uses 10k series, 15k to ground and 10 nF to ground at the ADC. Nominal gain=0.6; at 5.5 V, including 1% worst-case resistor ratio, ADC maximum is approximately 3.326 V, slightly above nominal rail but below VDD+0.3 V. At normal USB maximum 5.25 V it is <=3.175 V. Effective source resistance 6k gives fc=2.65 kHz (with ideal low-Z joystick), about -0.58 dB at 1 kHz. Pot source impedance lowers fc and creates some transfer nonlinearity; assume >=10k pots and calibrate endpoints in firmware. Use long ADC acquisition time (>=55.5 cycles) to settle the sampling capacitor. Four buttons and joystick switch each have independent external 10k pull-ups and distinct GPIOs.

USB main routes are short and paired with symmetric series-resistor fanouts, over an unsplit reference plane. The connector breakout has short uncoupled joins needed for reversible contacts. No USB compliance or measured impedance claim is made. Firmware/HID descriptors are outside scope.

Sources: [STM32 datasheet](https://www.st.com/resource/en/datasheet/stm32f103c8.pdf), [LDO datasheet](https://www.ti.com/lit/ds/symlink/tlv1117lv.pdf), [PTC catalog](https://www.lcsc.com/product-detail/C163512.html), [USB ESD catalog](https://www.lcsc.com/product-detail/C7519.html), [joystick header](https://www.lcsc.com/product-detail/C157991.html), [buttons](https://www.lcsc.com/product-detail/C318884.html). All BOM parts have LCSC IDs; live stock and assembly sourcing are order-time checks.

CPL: lower-left origin, mm, Y up, top-side rotations. All SMT components are included; USB shell stakes must also be soldered. Exact ERC/DRC/parity reports are in evidence/. This revision has not been built or measured.

Router failures: []

The local USB footprint moves the stock edge-crossing silkscreen onto F.Fab; connector pads and mechanical geometry are unchanged. C19666 is Samsung CL10A475KO8NNNC,4.7uF16V X5R10%, used only on5V/3.3V rails.
