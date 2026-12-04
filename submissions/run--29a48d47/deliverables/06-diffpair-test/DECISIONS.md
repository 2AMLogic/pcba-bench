# Four-channel LVDS bench coupon

J2 and J3 alternate signal and return starting with channel 1 on square pin 1. U1–U4 convert LVTTL to differential signals. Each input has a 10 kΩ pull-down. U5–U8 recover LVTTL into high-impedance loads. Each receiver has a 100 Ω shunt directly on the differential path. Local 100 nF bypass capacitors supplement 10 µF at the 3.3 V input.

Order JLC04161H-7628, four layers, 1.6 mm. Top signal, L2 GND, L3 3.3 V, bottom utility. The top prepreg is 0.2104 mm and finished top copper is 0.035 mm. Assuming dielectric constant 4.4, the IPC microstrip estimate Z0 = 87/sqrt(Er+1.41) ln[5.98h/(0.8w+t)] with edge coupling Zdiff = 2 Z0 [1−0.48 exp(−0.96s/h)] gives 103.0 Ω for w=0.23 mm and s=0.21 mm. The central runs follow this geometry. Symmetric transitions spread to the package and termination pads. Order controlled impedance and have the fabricator confirm finished geometry. See https://jlcpcb.com/impedance .

All four pairs use the same front-layer geometry. Centerline lengths from the routed vertices in millimetres, P/N in channel order: 39.8601/39.8601, 39.8601/39.8601, 39.8601/39.8601, 39.8601/39.8601. No pair changes layers. Each pair has zero nominal centerline skew.

## Verification

 ** ERC messages: 0  Errors 0  Warnings 0
** Found 0 DRC violations **
** Found 0 unconnected pads **
** Found 0 Footprint errors **

Headers marked through-hole are hand soldered. BOM availability and placement-library rotation have not been confirmed with a live assembly order.
