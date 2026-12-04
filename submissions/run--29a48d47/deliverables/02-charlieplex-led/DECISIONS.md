# Nine-pixel AVR display

Use a regulated 3.3–5 V supply. U1 uses the factory internal RC clock and divide-by-eight fuse (1 MHz). Leave RESET enabled. C1 bypasses VCC and R5 pulls reset high. J2 is the conventional 6-pin ISP viewed from the component side. The programmer connects directly to PB0/MOSI, PB1/MISO and PB2/SCK. Each shared pin drives the matrix only through 470 Ω. The matrix presents a few mA of load during programming. Use a push-pull, target-voltage-compatible ISP programmer.

L1–L4 correspond to PB0, PB1, PB2 and PB3. Scan one pair at a time with the other two pins high impedance. Anode/cathode pairs for D1 through D9 are 1/2, 2/1, 1/3, 3/1, 1/4, 4/1, 2/3, 3/2 and 2/4. Two 470 Ω resistors are always in series. At 5 V and 2 V forward drop, peak current is 3.19 mA (3.55 mA for 1.7 V and −1% resistance). Allowing 10 mA for the AVR at the selected clock leaves the board well below 100 mA. Machine-place the red LEDs and SOIC AVR on top and hand solder both headers.

## Verification

 ** ERC messages: 0  Errors 0  Warnings 0
** Found 0 DRC violations **
** Found 0 unconnected pads **
** Found 0 Footprint errors **

Headers marked through-hole are hand soldered. BOM availability and placement-library rotation have not been confirmed with a live assembly order.

Component identification: [2.54 mm header PZ254V-11-02P](https://www.lcsc.com/product-detail/C492401.html). [KT-0603R red indicator](https://www.lcsc.com/product-detail/C2286.html).
