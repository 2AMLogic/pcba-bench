# Sensored BLDC controller — run--aeaf4b2c

70 x 90 mm, four copper layers. Current-limited bench input, 12–24 V,
0.5 A continuous / 1 A peak motor phase target. Firmware is required for Hall
commutation and is out of scope. Do not use for regenerative or externally
back-driven loads. The integrated bridge is TI DRV8313PWPR (C92482), 60 V
operating rating, 2.5 A class; its three IN and EN signals are independent.
Pin assignments and the locally authored symbol come directly from TI's datasheet:
https://www.ti.com/lit/ds/symlink/drv8313.pdf. PowerPAD is ground; PGND1/2/3
are separate low-side source pins returned through the common shunt.

ATMEGA328P-AU uses its internal RC clock (factory divide or programmed 8 MHz).
All supply/ground pins are connected and bypassed. Hall pins PC1/2/3 are 5 V
logic inputs with 10 kohm pull-ups to the regulated 5 V rail. J3 carries 5 V,
GND, Hall A, Hall B, Hall C. PC0/ADC0 reads the 10 kohm speed pot wiper.
Three timer-capable pins PD6/PD5/PD3 provide PWM A/B/C; PD4/PD7/PB0 provide
EN A/B/C. ISP follows the standard 2x3 pinout and RESET is pulled up.
PB1 drives the fault LED through 1 kohm. AREF is bypassed to ground.

RS1 is 0.1 ohm, 1%, 1 W, 2512. All phase low-side source current returns through
it. Its dissipation is 0.1 W at 1 A. DRV8313's integrated comparator compares
COMPP=shunt with COMPN=IREF. IREF uses 32.4 kohm over 1 kohm from V3P3:
3.3*(1/33.4)=98.80 mV, giving nominal trip 0.988 A. Regulator tolerance,
resistor tolerance and +/-7 mV comparator offset broaden this trip point;
it is not precision current regulation. nCOMPO is pulled up and wired both to
MCU INT0/PD2 and the driver's active-low nRESET: an overcurrent immediately
suppresses the bridge. Firmware must latch all EN outputs off on the interrupt
and require deliberate restart; without that latch the comparator can chatter
as current decays. The independent driver fault pin is biased but not read by
a dedicated MCU pin; the current fault is the required interrupt path.

J4 RUN switch connects +5 V to nSLEEP. A 10 kohm pull-down holds nSLEEP low
whenever RUN is open, independently of firmware. Internal EN pull-downs keep
bridge channels disabled during MCU reset. External supplies must never feed
Hall or programming power while motor input is absent without considering backfeed.

Input has a 1.5 A / 63 V fuse, 60 V SS56 reverse series diode, SMBJ24A clamp
(38.9 V rated clamp), and 100 uF / 50 V bulk capacitor. The DRV8313 has ample
voltage margin. The LM317 has a 40 V differential rating; the chosen TVS is
close to that limit in its specified pulse test, so this is a conservative lab
board, not a qualified high-energy transient or automotive input.

LM317 SOT223 sets Vout=1.25*(1+360/120)+Iadj*360, about 5.02 V. The divider
provides 10.4 mA minimum load. Budget MCU <=10 mA, Hall 20 mA, LED <=3 mA,
other bias <=3 mA plus divider ~10.4 mA: about 47 mA. At 24 V, regulator
loss ~0.9 W; output-tab copper spreading is necessary. Thermal adequacy is an
estimate requiring final copper/temperature review. Input and output are bypassed.

Headers, Hall connector, speed pot and radial bulk capacitor are hand fitted;
CPL contains all SMT parts. The bridge's standard footprint includes thermal holes
and a windowed exposed-pad mask; inspect paste/thermal-via tenting with assembly.
STATUS.md and evidence/ record actual final routing and validation findings.
Any incomplete phase/control routing or insufficient copper is an admitted gap,
not a claim of a working motor controller. No motor/thermal validation was measured.

Final outcome: incomplete. The retained routed revision has driver escape shorts
and five native open connections. It must not be fabricated/assembled as a working
motor controller. A later manual repair increased violations and was reverted;
the supplied fabrication files correspond to the retained earlier revision.
The board lacks an explicitly authored all-35-um stackup; order 1 oz on all layers
and author/verify that stackup before release. These are known R1/R12/R13/layout
gaps. Regulator copper and current paths still require a finished-layout review.

Final native evidence: ERC errors 0, DRC errors including opens 17, open connections 5. Toolkit errors 120. Pad-net assignment mismatches 0. See reports for locations.
