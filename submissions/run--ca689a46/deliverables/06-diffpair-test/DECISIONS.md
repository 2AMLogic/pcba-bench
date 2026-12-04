# Four-channel LVDS coupon — run--ca689a46

80 x 65 mm, four copper layers, ordinary plated through vias only. External regulated 3.3 V on J1 pin 1, ground on pin 2. Four SN65LVDS1DBVR drivers and four SN65LVDS2DBVR receivers. Each driver input has a 10k pull-down, so an undriven channel outputs low. Each receiver has a 100 ohm 1% differential termination. Receiver output is for high-impedance instruments, not a 50 ohm scope input.

J2 inputs and J3 outputs use 2x4 2.54 mm headers. Odd pins 1,3,5,7 are channels 1–4; adjacent even pins 2,4,6,8 are all ground. All headers are hand soldered and excluded from CPL. Each IC has a local 100 nF bypass; input bulk is 10 uF. Budget approximately 120 mA maximum for a bench supply, depending on toggle rate and output load.

Order JLCPCB JLC04161H-7628 stackup: nominal 1.6 mm, outer copper 0.035 mm, inner 0.0152 mm, outer dielectric 0.2104 mm 7628 with Er=4.4, core 1.065 mm with Er=4.6. F.Cu carries pairs, In1.Cu is the continuous ground reference, In2.Cu is also ground, B.Cu carries supporting signals. No plane splits or signal tracks on either internal plane. Ground vias and connector through-hole ground pads tie planes together. No pair changes layer; no vias in SMT pads.

Pair width w=0.25 mm, edge gap s=0.20 mm. First-order edge-coupled microstrip estimate: Z0=87/sqrt(Er+1.41)*ln(5.98*h/(0.8*w+t))=60.56 ohm; Zdiff=2*Z0*(1-0.48*exp(-0.96*s/h))=97.78 ohm for h=0.2104 mm and t=0.035 mm. This is an analytical approximation excluding solder mask, not a field-solver or measured certification. Order 100 ohm controlled impedance with the stated stackup. Small symmetric pad fanouts depart from the uniform coupled cross-section; long central runs are tightly coupled over ground.

Pair geometry is mirrored about each channel centerline, including fanout and termination connection. The following are sums of actual generated straight track segments; no via contribution because pairs have none:

- CH1_P: 34.476015 mm
- CH1_N: 34.476015 mm
- CH2_P: 34.476015 mm
- CH2_N: 34.476015 mm
- CH3_P: 34.476015 mm
- CH3_N: 34.476015 mm
- CH4_P: 34.476015 mm
- CH4_N: 34.476015 mm

Every P/N skew is zero to numerical precision, below 0.1 mm. evidence/lengths.json contains the numerical report. Termination pads lie directly on the pair path near each receiver, with no long branch stubs.

Sources: [TI SN65LVDS1/2 datasheet, pin tables and operating conditions](https://www.ti.com/lit/ds/symlink/sn65lvds1.pdf), [JLC stackup](https://jlcpcb.com/impedance), [driver catalog](https://www.lcsc.com/product-detail/C465731.html), [receiver catalog](https://www.lcsc.com/product-detail/C38204.html). See BOM for all LCSC codes. Stock is an order-time check. Gerbers, drills, BOM and top-side CPL are in fab/. Placement origin is lower-left, mm, Y upwards. Validation reports in evidence/ are authoritative; no physical testing or eye-diagram claim is made.

Router failures: []
