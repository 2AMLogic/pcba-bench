# SDRAM test vehicle — run--ca689a46
135x100mm,six layers,ordinary0.3mm through vias, no blind/buried/via-in-pad. STM32F429ZIT6 and ISSI IS42S16400J-7TL (64Mbit,4banks x4096rows x256columns x16bits=8MiB). All16data,12address,2bank,2DQM and6clock/control lines connected using FMC AF12. FMC bank1 usesPC2 SDNE0 andPC3 SDCKE0. WE=PC0,RAS=PF11,CAS=PG15,CLK=PG8. Complete signal mapping is in schematic and exported netlist.

Clock:8MHz CTS crystal,33pF each gives16.5pF plus estimated3.5pF stray=20pF load. Firmware PLLM=8,PLLN=192,PLLP=2,HCLK96MHz,SDCLK=HCLK/2=48MHz. Period20.833ns. SDRAM143MHz speed grade has ample cycle-frequency margin. ConfigureCAS2,12rowbits,8columnbits,16bit width,4banks; conservative timings TMRD2,TXSR4,TRAS3,TRC4,TWR2,TRP2,TRCD2 cycles, refresh interval<=15.625us (4096refresh/64ms), nominal FMCrefresh count730 after20cycle compensation. Firmware must perform JEDEC startup/precharge/refresh/mode-register sequence and memory test. No firmware supplied. BOOT0/BOOT1pulldown,NRSTpullup/bypass,PDR_ONhigh,VBATon3.3V; unattended boot from programmed internalflash. Internal core regulator has separate2.2uF oneachVCAP.

5V input ->TLV1117LV33. Budget estimate MCU100mA at96MHz,SDRAM70mA,LED3mA,LDOquiescent2mA,margin25mA,total200mA<230mA. Disable unusedperipherals and use normalbenchtest; worst-case maximum-silicon current for every possible firmware workload is not proven. At5.25V,0.2A,Pd=.39W. Copper onbothfaces plus5thermalvias around outputtab, estimated100C/W rise39C,69Cjunction at30Cambient. Thermal/current measurements not available. Separate100n perMCUVDD,VBAT,VDDA,VREF+ and everySDRAMVDD/VDDQ. VDDAhas10ohm seriesfilter,1uF pluslocal100n. Ground planeIn1 and3.3VplaneIn4 carry no signaltraces; vias create normalantipads but no intentional plane splits.

J2SWD1=3.3Vsense,2SWDIO,3GND,4SWCLK,5NRST. J3UART1GND,2TX/PA9,3RX/PA10,3.3Vlogic. PASS PC13,FAIL PC14,eachsinksredLEDthrough1k. Headers hand soldered; allSMTontop.

Impedance stackup JLC06161H-2116A,nominal1.6mm:outerCu35um,2116prepreg116.4um Er4.16,innerCu15.2um,core130um Er4.6,innerCu15.2um,centraldielectric932.8um,innerCu15.2um,core130um,innerCu15.2um,prepreg116.4um,outerCu35um. Outerbuswidth0.18mm,innerbuswidth0.20mm. IPC outer microstrip approximation Z0=87/sqrt(Er+1.41)*ln(5.98h/(0.8w+t)) gives50.1ohm onbothfaces (bottom referenced to3.3Vplane). Inner buried-microstrip approximation usinguniformEr4.6 andfinite-thickness effectivewidth estimates approximately47–50ohm adjacentto130umcore. These approximations require fab fieldsolver confirmation. Soldermask andetch tolerance require controlled-impedance fab review; nofieldsolversimulation is claimed. Localbypasses couple the two referenceplanes. In1/In4 are dedicatedplanes;In2/In3 carrysignals.

IMPORTANT INCOMPLETE REQUIREMENTS: bus is routed but not length tuned. The exact per-net planar length and conservative1.6mmperthrough-via addition are in evidence/bus-lengths.json. These are copper centerline sums, excluding componentpad-internaldistance; branches/extra route segments would make the sum conservative. The four requested matchinggroups andclock-relative limits are not claimed satisfied. Data/address layerseparation and3-widthclockclearance are not enforced. This is a manufacturable connectivity prototype only if the finalDRC is clean, not a completed qualified length-matching testvehicle. Do not infer48MHz timing closure from nominalclock calculations.

Sources: https://www.st.com/resource/en/datasheet/stm32f429zi.pdf ; https://www.issi.com/WW/pdf/42-45S16400J.pdf ; https://jlcpcb.com/impedance ; https://www.lcsc.com/product-detail/C84808.html ; https://www.lcsc.com/product-detail/C1523863.html ; https://www.ti.com/lit/ds/symlink/tlv1117lv.pdf . CPLlowerleftorigin,Yup,mm. Fabregenerated fromfinalboard;ERC/DRC/parityreports in evidence.


FINAL STATUS: INCOMPLETE — DO NOT FABRICATE THIS BOARD AS A FUNCTIONAL ASSEMBLY. The schematic is complete and passes ERC, but the PCB has unresolved connections listed in evidence/drc.rpt. Length matching, clock spacing, group separation and uniform impedance are incomplete. Some repair segments use0.15mm width, departing from the intended0.18/0.20mm cross sections. All deliverables reflect this final partial layout; Gerbers are supplied for review, not authorization to manufacture. Nine other boards in this run have complete connectivity.

Final copper length sums, including1.6mm pervia, are conservative because redundant same-net routes may be included. They are not matched point-to-point path lengths and must not be interpreted as timing qualification.

|Net|Planar mm|Vias|Including vertical mm|
|---|---:|---:|---:|
|DQ0|27.243|2|30.443|
|DQ1|29.091|2|32.291|
|DQ2|41.324|2|44.524|
|DQ3|43.997|2|47.197|
|DQ4|44.52|2|47.72|
|DQ5|46.455|2|49.655|
|DQ6|44.72|2|47.92|
|DQ7|44.744|2|47.944|
|DQ8|51.32|3|56.12|
|DQ9|49.06|4|55.46|
|DQ10|46.884|4|53.284|
|DQ11|45.484|4|51.884|
|DQ12|45.074|4|51.474|
|DQ13|33.619|2|36.819|
|DQ14|33.463|2|36.663|
|DQ15|31.274|2|34.474|
|LDQM|63.787|2|66.987|
|UDQM|61.867|1|63.467|
|A0|73.278|2|76.478|
|A1|78.308|2|81.508|
|A2|73.263|2|76.463|
|A3|77.003|2|80.203|
|A4|76.101|2|79.301|
|A5|69.808|3|74.608|
|A6|67.973|2|71.173|
|A7|65.124|2|68.324|
|A8|62.114|3|66.914|
|A9|64.074|1|65.674|
|A10|58.776|2|61.976|
|A11|60.145|1|61.745|
|BA0|42.471|3|47.271|
|BA1|43.988|3|48.788|
|WE_N|2.563|1|4.163|
|CAS_N|1.363|1|2.963|
|RAS_N|1.963|1|3.562|
|CS_N|1.963|1|3.562|
|CKE|72.265|2|75.465|
|SDCLK|40.374|1|41.974|
