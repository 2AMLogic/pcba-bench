# USB full-speed joystick controller

The STM32F103 USB FS device uses an 8 MHz, 12 pF crystal with two 20 pF loads and an estimated 2 pF of parasitics. The PLL generates 72 MHz and the USB prescaler derives 48 MHz. Firmware drives USB_ATTACH high after USB initialization to connect the 1.5 kΩ D+ pull-up. The CC pins have independently routed 5.1 kΩ sink resistors. USBLC6-2SC6 clamps the data lines and VBUS. A 200 mA hold-current PTC protects the input. Only 1 µF is connected to the fused VBUS rail locally, with the other bypass capacitance after the LDO.

Assumes a passive joystick with two approximately 10 kΩ potentiometers. At 5.5 V, the 10 kΩ/13 kΩ attenuation limits the ADC input to about 3.11 V. The 15 nF capacitors give a nominal pole of 1.88 kHz with a low impedance source and at least about 1.65 kHz with the assumed wipers. Use a long ADC sample time. Plan 65 mA for the STM32 and LED, below 3 mA for switches and joystick, and 2 mA for LDO, pull-ups and margin. Even with a 0.35 V budget for fuse drop at 100 mA, the AP2112 has headroom at 4.35 V connector voltage. SWD and joystick connectors are hand-soldered.

USB routing needs a coupled-pair and skew review before claiming compliance. No prototype, firmware, enumeration or ESD testing was performed.

Sources: [MCU](https://www.st.com/resource/en/datasheet/stm32f103c8.pdf), [LDO](https://www.lcsc.com/product-detail/C51118.html), [ESD array](https://www.lcsc.com/product-detail/C7519.html).

## KiCad verification

The final board check reports 11 layout findings, 4 unconnected items and 0 schematic-to-PCB parity findings. See the supplied ERC and DRC reports. The board still needs layout corrections before ordering. Remaining check types include courtyards overlap, shorting items, silk edge clearance, silk over copper, silk overlap, solder mask bridge, unconnected items. Solder USB shell tabs by hand if needed.
