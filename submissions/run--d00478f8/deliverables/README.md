# run--d00478f8
All ten briefs attempted within the 60-minute window. Each directory contains its KiCad10 project, custom pin-block symbol library, Gerbers/drills, LCSC BOM, top-side SMT CPL and per-board decisions. Through-hole parts and the acquisition board socketed Pico module are BOM hand-assembly items, excluded from CPL.

| Board / design notes | PCB footprints | Copper layers | ERC / DRC / unconnected / parity findings |
|---|---:|---:|---:|
| [00-simple-led](00-simple-led/DECISIONS.md) | 3 | 2 | 0 / 0 / 0 / 0 |
| [01-voltage-divider](01-voltage-divider/DECISIONS.md) | 4 | 2 | 0 / 0 / 0 / 0 |
| [02-charlieplex-led](02-charlieplex-led/DECISIONS.md) | 19 | 2 | 0 / 0 / 0 / 0 |
| [03-usb-joystick](03-usb-joystick/DECISIONS.md) | 43 | 4 | 0 / 0 / 0 / 0 |
| [04-stm32-devboard](04-stm32-devboard/DECISIONS.md) | 23 | 2 | 0 / 0 / 0 / 0 |
| [05-bldc-motor-controller](05-bldc-motor-controller/DECISIONS.md) | 49 | 4 | 0 / 0 / 0 / 0 |
| [06-diffpair-test](06-diffpair-test/DECISIONS.md) | 28 | 4 | 0 / 0 / 0 / 0 |
| [07-matchgroup-test](07-matchgroup-test/DECISIONS.md) | 49 | 6 | 0 / 0 / 0 / 0 |
| [08-precision-acquisition](08-precision-acquisition/DECISIONS.md) | 65 | 4 | 0 / 0 / 0 / 0 |
| [09-usbc-pd-power](09-usbc-pd-power/DECISIONS.md) | 49 | 4 | 0 / 0 / 0 / 0 |

All ten have zero findings under the delivered KiCad project rules, and zero independent physical-pad/schematic netlist mismatches. `evidence/` holds reports, schematic PDF and per-layer SVGs. `fab/gerbers.zip` contains copper/mask/silk/paste/outline/drills and Gerber job; BOM/CPL remain separate. PCB coordinates use upper-left origin, CPL positive Y upward; all SMT top. No stock reservation or assembly purchase made.

**This is not a claim that all ten meet every requirement or need no further engineering.** The SDRAM attempt07 explicitly misses length matching, clock-relative length and qualified all-layer impedance/separation (R4–R7). Other important limits include motor-controller power escape necks/current-sense freewheel coverage, PD 15V UVLO margin, and acquisition protection leakage/input-source accuracy assumptions. Read each DECISIONS.md for complete assumptions. Designs are unpowered and untested; firmware is outside the hardware scope. Automated checks do not establish USB compliance, ADC performance, PD interoperability or thermal performance.

The motor controller requires1oz inner copper in addition to1oz outer. Four-layer signal boards otherwise use stated JLC7628 geometry. SDRAM custom six-layer stack remains unqualified and requires fab selection/engineering work. No existing board designs were consulted or copied; circuits/layouts were generated for these briefs using public part data and KiCad libraries.
