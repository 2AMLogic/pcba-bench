# STM32F103 SWD development board

USB-C is power only. CC1 and CC2 have independent 5.1 kΩ sink terminations. The 3.3 V AP7361C SOT-223 regulator is rated for up to 1 A, and is used here at a 300 mA design load. At 5.5 V and 3.3 V the nominal dissipation is 0.66 W. Using the manufacturer’s 110 °C/W reference-board θJA gives approximately 103 °C junction at 30 °C ambient. The ground tab is tied to broad ground copper. Supply ripple and actual thermal rise require board measurements.

All three VDD pins, VDDA and VBAT are bypassed locally. VDDA uses a 10 Ω series element with a 100 nF bypass. BOOT0 and PB2/BOOT1 default low. The 8 MHz crystal has a 12 pF rated load. Two 20 pF capacitors give 12 pF with an estimated 2 pF board/pin parasitic contribution. Firmware may configure the PLL for 72 MHz. PC13 sinks the LED current. The SWD header exposes target sense, data, clock, ground, reset and trace output. Hand-solder J2.

Sources: [STM32F103C8](https://www.st.com/resource/en/datasheet/stm32f103c8.pdf), [regulator](https://www.diodes.com/datasheet/download/AP7361C.pdf), [crystal](https://www.lcsc.com/product-detail/C2995647.html). Firmware and physical testing are pending.

## KiCad verification

The final board check reports 2 layout findings, 0 unconnected items and 0 schematic-to-PCB parity findings. See the supplied ERC and DRC reports. The two remaining findings are silkscreen warnings at the edge-mounted USB receptacle. Solder the shell tabs by hand if the SMT assembly process leaves them unsoldered.
