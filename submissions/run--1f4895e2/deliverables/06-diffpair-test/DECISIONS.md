# Four-channel LVDS link coupon

The 3.3 V LVTTL inputs use 10 kΩ pulldowns. Each TI SN65LVDS1 driver feeds a separate SN65LVDS2 receiver with a 100 Ω ±1% termination at its inputs. Headers alternate signal and ground. Apply a regulated 3.3 V source to J1 and probe the output with a high-impedance instrument. All three through-hole headers are hand-soldered after SMT.

Order JLCPCB’s 1.6 mm four-layer 3313 stackup with impedance control, select L1-to-L2 edge-coupled microstrip and specify 100 Ω differential. The coupling region on F.Cu uses 0.12 mm width and 0.20 mm edge gap, L2 is ground, and L3 is 3.3 V. The outer dielectric in JLCPCB’s controlled-impedance calculation is 3.5 mil (0.0889 mm), nominal εr 4.1, and 35 µm finished copper. The first-order IPC microstrip approximation gives Z₀ = 51.9 Ω, and Zdiff ≈ 2Z₀[1 − 0.48exp(−0.96g/h)] = 98.1 Ω. This estimate excludes solder mask and pad discontinuities. Confirm the finished stackup and impedance geometry with JLCPCB at order time. The launches and resistor sections flare symmetrically.

| Channel | P track (mm) | N track (mm) | Skew (mm) |
|---|---:|---:|---:|
| 1 | 34.911 | 34.911 | 0.000 |
| 2 | 34.911 | 34.911 | 0.000 |
| 3 | 34.911 | 34.911 | 0.000 |
| 4 | 34.911 | 34.911 | 0.000 |

All link pairs stay on F.Cu. The listed values are routed copper centerline lengths. Physical impedance and link behavior have yet to be measured.

Sources: [TI transceiver data](https://www.ti.com/lit/ds/symlink/sn65lvds1.pdf), [JLCPCB impedance tool](https://cart.jlcpcb.com/client/template/placeOrder/impedance.html).

## KiCad verification

The final board check reports 0 layout findings, 0 unconnected items and 0 schematic-to-PCB parity findings. See the supplied ERC and DRC reports.
