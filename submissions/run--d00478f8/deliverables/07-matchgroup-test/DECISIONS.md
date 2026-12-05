# SDRAM test vehicle — engineering limitations explicitly retained
120 x 95 mm, six layers. STM32F429ZIT6 internal FMC connects to one ISSI IS42S16400J-7TLI, 64 Mbit (8 MiB), 16-bit SDR SDRAM. This attempt is electrically complete in intent but is **not a completed length-matched test vehicle**: the required 5 mm match-group spread, 10 mm clock-relative matching, all-layer 50 ohm impedance and data/address separation have not been achieved or qualified. Do not treat this package as satisfying R4–R7. Fabrication files are generated for inspection; engineering rework is required before claiming the brief is met.

## Electrical mapping and clock plan
Data D0–D15: PD14,PD15,PD0,PD1,PE7,PE8,PE9,PE10,PE11,PE12,PE13,PE14,PE15,PD8,PD9,PD10. Address A0–A11: PF0,PF1,PF2,PF3,PF4,PF5,PF12,PF13,PF14,PF15,PG0,PG1. BA0=PG4, BA1=PG5, LDQM=PE0, UDQM=PE1. SDCLK=PG8, SDCKE0=PC3, SDNE0=PC2, SDNRAS=PF11, SDNCAS=PG15, SDNWE=PC0. Select AF12 for FMC. All address, bank, data and independent byte masks connect; NC SDRAM pins36/40 unused.

8 MHz crystal, CL12pF with18pF per leg and approximately3pF stray. PLL M8,N192,P2 gives96MHz core/HCLK; FMC SDRAM clock divide2 gives48MHz (20.833ns period), well below memory143MHz rating. Initial firmware timing: CAS3, tRCD=2 clocks, tRP=2, tRAS=3, tRC=4, tWR=2, tXSR=4, tMRD=2; these are conservative starting settings against SDR datasheet timing, not measured closure. Configure12 row/8 column address bits,4 banks,16-bit width, clock enabled, precharge-all, auto-refresh and mode-register sequence. For4096-row/64ms refresh, target approximately750 SD clocks between refresh commands minus controller overhead. Firmware excluded; verify actual timing minima from selected speed grade before bring-up.

BOOT0 and PB2/BOOT1 pulled down for unattended internal-flash boot. NRST10k/100nF. PDR_ON tied3.3V. VDD/VBAT connected3.3V, all VSS/VSSA ground; analog VDDA/VREF+ via10ohm RC filter. Separate100nF per physical supply pin, extra bulk, VCAP1 andVCAP2 each two1uF ceramic caps (2.0uF nominal, within2.2uF +/-20%). Headers: J2 1=3.3V sense,2=SWDIO,3=GND,4=SWCLK,5=NRST,6=SWO. J3 1=GND,2=PA9 TX,3=PA10 RX,3.3V logic. GPIO PG6 pass / PG7 fail drive red LEDs through1k; colour distinction is by silk.

## Power and manufacturing
External regulated5V +/-5% only. AP7361C3.3V linear regulator,10uF input/output. Budget MCU80mA at96MHz, SDRAM140mA active allowance, LEDs2.6mA and other margin5mA:227.6mA, under230mA design ceiling. Actual simultaneous current maxima are unmeasured; firmware must keep unused peripherals disabled. At5.25V and0.23A regulator dissipation about0.449W; with large ground tab/plane connection, assumed60C/W gives27C rise at30C ambient, below125C junction. Thermal assumption requires hardware validation.

Six copper layers: F signals / L2 dedicated ground / L3 signals / L4 signals / L5 dedicated3.3V / B signals. Neither dedicated plane carries tracks. Ordinary plated-through vias,0.5/0.2mm fanout,0.6/0.3mm other; no blind/buried/microvias. Fanout vias outside component lands; no intentional via-in-pad. All SMT top, through-hole headers hand soldered.

Proposed1.6mm custom stack:35um outer copper,15.2um inner, outer dielectric0.0994mm FR4 each,0.5mm cores and0.2504mm central prepreg, nominalDk4.2. Copper+dielectrics sum1.58mm before masks. This stack is a design proposal, **not confirmed against a selectable JLC stackup**. Outer0.15mm microstrip width estimates Zse=87/sqrt(4.2+1.41)*ln(5.98*0.0994/(0.8*0.15+0.035)) approximately49.4ohm. Inner-layer trace impedance has not been solved; the route uses0.15mm on inner signal layers too, so the all-layer50ohm requirement is not met. No impedance fabrication claim is made.

## Verification and known gaps
Actual ERC/DRC, schematic netlist comparison and routed-length totals in evidence. All length totals include full via-barrel length as a conservative upper bound including stubs, not a solved propagation-delay model. Match-group report is appended below after export. No serpentine tuning, crosstalk qualification or hardware memory test. Clock separation and group layer separation are incomplete. These limitations are intentional disclosures, not waived checks. Review any residual ERC/DRC/unconnected results directly. No firmware supplied.

Sources: [MCU datasheet / FMC alternate functions](https://www.st.com/resource/en/datasheet/stm32f429zi.pdf), [SDRAM datasheet and selected speed grade](https://www.lcsc.com/product-detail/C2979137.html), [MCU catalog](https://www.lcsc.com/product-detail/C84808.html), [regulator datasheet](https://www.diodes.com/assets/Datasheets/AP7361C.pdf).

## Build and assembly conventions
KiCad 10; all SMT parts on top. BOM includes hand-soldered through-hole parts; CPL includes SMT only. Placement coordinates use the same absolute origin as Gerbers, with positive Y upward (PCB file Y downward). Rotation is KiCad top-side counterclockwise, pin 1 shown on fabrication and silkscreen artwork. Custom pin-block symbols are embedded and supplied in lib/. No firmware supplied.

Evidence: evidence/erc.json, drc.json, netlist.xml, stats.json and schematic.pdf are generated from delivered files. The independent pin-net comparison in stats.json compares the exported schematic netlist to every physical PCB pad. DRC uses schematic parity; no reported violations are intentionally suppressed. Public catalog availability is not a reservation of stock.

## Actual routed group totals (mm)

lower byte: minimum 35.037, maximum 56.569, spread 21.532.
SD_D0=36.359, SD_D1=35.037, SD_D2=39.478, SD_D3=39.510, SD_D4=49.349, SD_D5=46.741, SD_D6=47.355, SD_D7=45.347, SD_LDQM=56.569

upper byte: minimum 51.309, maximum 73.801, spread 22.492.
SD_D8=60.642, SD_D9=61.944, SD_D10=60.548, SD_D11=57.435, SD_D12=60.998, SD_D13=53.904, SD_D14=52.387, SD_D15=51.309, SD_UDQM=73.801

address/bank: minimum 36.254, maximum 78.816, spread 42.561.
SD_A0=64.121, SD_A1=61.000, SD_A2=66.430, SD_A3=62.849, SD_A4=78.816, SD_A5=78.128, SD_A6=62.728, SD_A7=63.744, SD_A8=61.042, SD_A9=65.066, SD_A10=48.918, SD_A11=65.917, SD_BA0=36.254, SD_BA1=40.586

command/clock: minimum 50.616, maximum 71.058, spread 20.442.
SD_CLK=52.014, SD_CKE=71.058, SD_CS=58.047, SD_RAS=50.616, SD_CAS=54.162, SD_WE=58.624

## Final automated checks
KiCad10.0.6: ERC 0, DRC 0, unconnected 0, schematic-parity findings 0; independent PCB-pad/netlist mismatches 0. 244 ordinary through vias. These are file/rule checks, not hardware validation. Engineering limitations above remain.
