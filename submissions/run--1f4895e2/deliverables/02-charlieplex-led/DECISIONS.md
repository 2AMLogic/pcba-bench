# 3 × 3 Charlieplex display

ATtiny85 uses its factory internal clock configuration. Keep RESET enabled and use a conservative ISP clock (≤125 kHz for the factory 1 MHz CPU clock). The ISP connects ahead of each LED series resistor. A shared programming output can drive an oppositely driven output through at least 1.12 kΩ, limiting loading to a few mA. Reset is held up by 10 kΩ. Connect one regulated supply to the target during ISP.

LED anode/cathode pairs D1–D9 are L0/L1, L1/L0, L0/L2, L2/L0, L0/L3, L3/L0, L1/L2, L2/L1, L1/L3. Drive one pair at a time, keeping the other pins high impedance. Every drive path has two 560 Ω ±1% resistors. Current at 5 V and Vf = 2 V is 2.68 mA nominal, and even with 0 V Vf, is at most 4.51 mA at 5 V. The AVR and one illuminated LED are comfortably inside the 100 mA budget. At 3.3 V, expect lower brightness. The two 2.54 mm headers are hand-soldered after top-side SMT.

Sources: [MCU](https://www.lcsc.com/product-detail/C89852.html), [LED](https://www.lcsc.com/product-detail/C2286.html), [drive resistors](https://www.lcsc.com/product-detail/C114629.html). Firmware and physical ISP verification are pending.

## KiCad verification

The final board check reports 0 layout findings, 0 unconnected items and 0 schematic-to-PCB parity findings. See the supplied ERC and DRC reports.
