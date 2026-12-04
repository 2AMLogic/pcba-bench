# Standalone PD converter

The STUSB4500 factory NVM profiles request 5 V, 15 V or 20 V; use a source advertising a compatible higher-voltage PDO. CC dead-battery contacts join the matching CC pins. VBUS_EN_SNK sinks Q1 gate current through 10 kΩ; a 12 V Zener limits VGS. Source at fused VBUS blocks forward feed when off. A 2 A, 125 V fuse protects the input. EN sees 15/(100+15) of switched VIN, or 0.65 V at 5 V and 1.96 V at 15 V. Thus a 5 V contract alone leaves the converter off.

TPS54302 accepts up to 28 V versus 21 V maximum nominal-contract tolerance. Vout = 0.596 × (1 + 73.2/10) = 4.96 V ahead of the shunt. At 21 V, 400 kHz and 10 µH the ripple is about 0.95 A peak-to-peak, giving a 3.48 A peak at 3 A DC. The shunt drops 30 mV and dissipates 90 mW at 3 A. INA226 address is 0x40; STUSB4500 address is 0x28. Telemetry is powered from the regulated output and accessible after successful negotiation. P-channel switching, switch-loop geometry, Kelvin pickup, copper current capacity and thermal margin need layout review before applying a load. No 3 A validation is claimed.

## Verification

 ** ERC messages: 0  Errors 0  Warnings 0
** Found 3 DRC violations **
** Found 3 unconnected pads **
** Found 0 Footprint errors **

See the accompanying ERC and schematic-parity DRC reports. Any unconnected pads or electrical DRC errors require correction before fabrication. Device operation, placement rotations and production availability have not been confirmed by an assembly order. Hand solder the through-hole parts after reflow.
