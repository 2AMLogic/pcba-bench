# 08-precision-acquisition — design decisions

## Architecture
- **ADC:** U1 is a TI **ADS131M04IPWR** (TSSOP-20, C2862562). It has 4 simultaneous-sampling 24-bit ΔΣ channels.
  - With its 8.192 MHz CLKIN, the default OSR 1024 gives 4 kSPS. Firmware should set OSR = 512 for **8 kSPS** (16 kSPS is also available).
- **MCU:** U3 is a **Raspberry Pi Pico** module (RP2040, native USB 1.1 full speed), LCSC C7203002.
  - The footprint is `Module:RaspberryPi_Pico_Common_THT`. The module is hand-soldered through its 2.54 mm edge holes, or it can be mounted on two user-supplied 1×20 socket strips.
  - The Pico's own micro-USB connector is the USB connection to the host.
  - USB bandwidth: 4 ch × 24 bit × 8 kSPS = 768 kbit/s plus framing, comfortably below the 12 Mbit/s full-speed rate. The SPI link at 8 MHz SCLK is also plenty.
- **ADC ↔ MCU wiring (SPI0):**
  - Pico GPIO16 (RX) ← DOUT.
  - GPIO17 → nCS.
  - GPIO18 → SCLK.
  - GPIO19 (TX) → DIN.
  - GPIO20 ← nDRDY.
  - GPIO21 → nSYNC/nRESET.
  - Firmware can therefore reset, read the ID register, configure, read back and stream the converter.
- **Clock:** X1 is a dedicated **8.192 MHz CMOS oscillator** (OT2JI-111-8.192M, 3225, C7425393). It runs from 3V3D, with its EN pin tied high, and feeds CLKIN through a 33 Ω series resistor (R17).
  - *I did not verify that this LCSC part is an oscillator and not a passive crystal, or its 4-pin pinout (EN/GND/OUT/VDD, Abracon ASE-style). Check before ordering.*

## Power (USB only)
- The Pico takes power from USB. Its VBUS pin (40) feeds U2, a **LP5907MFX-3.3** low-noise LDO (C80670, about 6.5 µVrms noise). U2 supplies **AVDD** only. This is the separate analog supply.
- **DVDD** (3V3D) comes from the Pico's own 3V3 regulator (pin 36).
- There is no second supply.
- **Bypassing:**
  - AVDD: 100 nF + 1 µF at the pin (C1, C2), plus 1 µF on the LDO output (C7).
  - DVDD: 100 nF + 1 µF (C3, C4).
  - CAP pin: 220 nF (C5).
  - Oscillator: 100 nF (C8).
- **Ground:** one continuous, unsplit GND plane on L2 (In1.Cu), plus a GND pour on B.Cu. AGND and DGND both go to that plane. L3 carries a 3V3D pour.
- The Pico AGND pin (33) is left unconnected because the Pico's ADC is unused. KiCad's Pico symbol types AGND as a power output, which clashes in ERC when it is tied to GND. On the module, AGND is internally referenced to the Pico's ground.

## Input range and front end (per channel, all 4 identical)
- **Supported input:** gain = 1, **±1.2 V differential full scale**. Each input leg must stay within **0 V … +2.4 V**, which means a common mode of 0.6–1.8 V (nominal 1.2 V).
  - This keeps every leg well inside the ADS131M04 absolute input range (AGND − 1.3 V … AVDD + 0.3 V).
  - It also keeps every leg inside the clamp-diode window, so the clamps never conduct within the supported range.
- **Connector:** each channel has a 1×3 2.54 mm header with pins P, N, GND (J1–J4, C124376). I chose it for bench wiring.
- **Protection:**
  - A 1 kΩ series resistor per leg (R1–R8).
  - A BAV99 dual diode per leg (D1–D8, C2500) clamps the leg to AVDD and to AGND.
  - The series 1 kΩ limits clamp current to about 10 mA for a ±12 V fault.
  - The BAV99 also provides some ESD protection behind the resistor.
- **Filter (matched):**
  - 1 kΩ per leg.
  - 1 nF C0G per leg to GND for the common mode (C10/C12, C13/C15, …): fc_cm = 159 kHz.
  - 10 nF differential (C11, C14, C17, C20): fc_diff = 1/(2π·2 kΩ·(10 nF + 0.5 nF)) ≈ **7.6 kHz**. That passes the 8 kSPS / 4 kHz Nyquist band (with some droop), and gives deep attenuation at the 4.096 MHz modulator rate.
  - The resistors and capacitors are identical between P and N legs and from channel to channel.
  - **Caveat:** the BOM uses 1 % resistors (C21190) and X7R for the 10 nF differential capacitor. For tighter matching, use 0.1 % resistors and C0G for the 10 nF.
- A 24-bit output format is not a claim of 24-bit accuracy.

## Placement
- The inputs, protection, filter and ADC are grouped in the left half of the board, marked "ANALOG" on the silkscreen.
- The Pico (USB and MCU) is on the far right.
- The oscillator sits next to CLKIN, on the digital side of the ADC.

## PCB / verification
- 82 × 56 mm, 4 layers (JLC04161H-7628): L1 signals, L2 solid GND, L3 3V3D pour, L4 GND pour plus signals.
- Tracks are 0.2 mm, clearance 0.15 mm, and vias are ordinary 0.6/0.3 mm through vias.
- kicad-cli DRC with schematic parity: **0 errors, 0 unconnected items, 0 parity issues**. ERC: 0 errors.

## Known gaps
- The Pico module is placed with its micro-USB at the bottom board edge. It is a THT/hand-solder item, but it is still listed in the BOM and CPL. JLC may not stock it for assembly, so it may have to be user-supplied.
- I did not do a guard-ring or analog-region pour separation beyond placement, by design: there is a single unsplit GND plane.
- I did not adjust `cpl.csv` rotations for JLC offsets, and Y values are negative (KiCad Y-up).
- The schematic uses net labels rather than wires. I generated it with `gen/b08.py`.
- There is no firmware (out of scope).
