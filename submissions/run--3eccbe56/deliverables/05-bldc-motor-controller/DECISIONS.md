# 05 – BLDC motor controller: NOT ATTEMPTED

No schematic, PCB, fab or assembly outputs exist for this board.

Reason: I did not have time to complete it with confidence within the one-hour session limit, so I stopped rather than ship an unverified design. The main blocker was the driver choice. The 12-24 V bus needs a driver rated well above 24 V. KiCad's DRV8311 symbols are only rated 3-20 V, which does not meet the requirement. A DRV8313 has no stock KiCad symbol, and I could not verify its pinout from the datasheet in the time I had. I did not want to hand over a guessed pinout.

An outline of the intended approach, for whoever picks this up (untested):
- ATmega328P-AU as the MCU, with a 6-pin ISP header.
- DRV8313 as the three half-bridge driver, with a custom symbol.
- Sense resistor with an LM393 comparator trip at about 1 A, gating nSLEEP and the INT0 pin.
- Buck regulator for the 5 V rail.
