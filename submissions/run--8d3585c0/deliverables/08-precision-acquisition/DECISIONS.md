# 08-precision-acquisition — Decisions

## STATUS: PARTIAL attempt, NOT manufacturable
This board was started in the last ~12 minutes of the session.
- The schematic is complete as a netlist: ERC 0 errors / 0 warnings.
- The PCB has every footprint placed (auto-grid placement, then `kct placement fix`), not a deliberate analog/digital floorplan. Routing was one time-limited autorouter pass; see "Verification" below for what is left unrouted.
- **Several BOM lines have no LCSC number** (ADC U5, oscillator X1, TVS D1–D4, 0.1 % 1 kΩ input resistors). The BOM is therefore not assembly-ready.
- Fab outputs (if present in fab/) were exported with the DRC safety floor overridden. Do not order them.

## Architecture (intended)
- ADC: TI ADS131M04 (4-channel simultaneous-sampling 24-bit ΔΣ, up to 32 kSPS/ch). Pinout comes from the KiCad library symbol ADS131M04xPW (TSSOP-20): 1 AVDD, 2 AGND, 3/4 AIN0P/N, 5/6 AIN1N/P, 7/8 AIN2P/N, 9/10 AIN3N/P, 11 SYNC/RESET, 12 CS, 13 DRDY, 14 SCLK, 15 DOUT, 16 DIN, 17 CLKIN, 18 CAP (220 nF), 19 DGND, 20 DVDD.
- Clock: dedicated 8.192 MHz CMOS oscillator X1 (ASE-style 3.2×2.5) into CLKIN, giving the nominal 8.192 MHz modulator clock (OSR selectable; 8 kSPS is well inside the range).
- MCU: ATmega32U4 with native USB FS, run at 3.3 V (VCC/AVCC on +3V3D; UVCC and VBUS sense on +5V) with an 8 MHz crystal. That keeps the SPI logic levels matched to the ADC's 3.3 V DVDD.
  - SPI: PB1 SCK, PB2 MOSI→DIN, PB3 MISO←DOUT, PB0 → CS. DRDY → PD0 (INT0). SYNC/RESET ← PD1.
  - Bandwidth: 4 ch × 24 bit × 8 kSPS = 768 kbit/s of payload. USB FS bulk (~8 Mbit/s usable) and 4 MHz SPI both have ample margin.
- Power, USB only: USB-C sink (5.1 kΩ on each CC), PTC fuse, USBLC6-2SC6 ESD on D+/D−/VBUS.
  - Digital 3.3 V: AMS1117-3.3 (+3V3D).
  - Analog 3.3 V: separate low-noise LP5907MFX-3.3 (+3V3A, 6.5 µVrms) feeding only the ADC AVDD.
  - Each ADC supply pin has local bypass: AVDD 100 nF + 1 µF, DVDD 100 nF.
- Inputs: J3–J6 are 2-pin 2.54 mm headers, one per differential channel (chosen for bench wiring).
  - Protection: a dual bidirectional TVS (PESD5V0S2BT-class, SOT-23) from each leg to GND, then 1 kΩ 0.1 % series resistors. These limit clamp current into the ADC's internal ESD diodes.
  - Filter: matched RC per leg, 1 kΩ + 1 nF C0G to GND (common mode, fc ≈ 159 kHz), plus 10 nF C0G across the pair (differential fc ≈ 7.2 kHz). Values are identical across P/N legs and across all channels.

## Known gaps / not verified
- Missing LCSC numbers (see above). AGND and DGND are one GND net (single ground plane on In1). No input-range scaling is provided: inputs must stay within the ADC's ±1.2 V full scale at gain 1.
- The ADS131M04's analog input range relative to AGND (AVDD 3.3 V, unipolar supply) was not checked against expected signal sources.

## Verification (final files)
- ERC 0/0. LVS (component match) clean.
- kicad-cli DRC: 0 clearance or short errors, but **37 unconnected items**. 16 nets are incomplete: +3V3A, +3V3D, +5V, VBUS, ADC_CS, ADC_DRDY, ADC_SYNC, AREF, CC1, CC2, DM_MCU, HWB, MISO, MOSI, RESET, SCK. The placement is not a real floorplan. Layout would need to be redone (analog front end grouped by the ADC, digital and USB on the other side) before routing.
- 4 layers: In1 is the GND plane, In2 the +3V3D plane.

## Correction (BOM check at end of session)
- The LCSC parts on the filter capacitors (C1588 1 nF, C57112 10 nF) are **X7R, not C0G**, even though the schematic values say "C0G". For a precision front end they should be replaced with C0G/NP0 parts. X7R's voltage and temperature coefficient degrade channel-to-channel matching.
- I checked C80670 (LP5907-3.3, 10 µVrms per LCSC) and C21120 (220 nF X7R, ADC CAP pin). Both are correct.
