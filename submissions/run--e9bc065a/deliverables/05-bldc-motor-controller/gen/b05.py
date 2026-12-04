import sys; sys.path.insert(0,'tools'); import gen
D='deliverables/05-bldc-motor-controller'
FP_DRV='Package_SO:HTSSOP-28-1EP_4.4x9.7mm_P0.65mm_EP2.85x5.4mm_ThermalVias'
left=[('4','VM','power_in'),('11','VM','power_in'),('1','CPL','passive'),('2','CPH','passive'),('3','VCP','passive'),('27','IN1','input'),('26','EN1','input'),('25','IN2','input'),('24','EN2','input'),('23','IN3','input'),('22','EN3','input'),('16','~{RESET}','input'),('17','~{SLEEP}','input'),('12','COMPP','input'),('13','COMPN','input')]
right=[('5','OUT1','output'),('8','OUT2','output'),('9','OUT3','output'),('6','PGND1','passive'),('7','PGND2','passive'),('10','PGND3','passive'),('15','V3P3OUT','power_out'),('18','~{FAULT}','open_collector'),('19','~{COMPO}','open_collector'),('14','GND','power_in'),('20','GND','power_in'),('28','GND','power_in'),('29','PAD','power_in'),('21','NC','no_connect')]
gen.make_symbol_lib(D+'/lib/board_lib.kicad_sym','DRV8313',left,right,fp=FP_DRV)
gen.EXTRA_LIBS['board_lib']=D+'/lib/board_lib.kicad_sym'
open(D+'/sym-lib-table','w').write('(sym_lib_table (version 7) (lib (name "board_lib")(type "KiCad")(uri "${KIPRJMOD}/lib/board_lib.kicad_sym")(options "")(descr "custom")))\n')
R6='Resistor_SMD:R_0603_1608Metric'; C6='Capacitor_SMD:C_0603_1608Metric'
def R(ref,val,lc,a,b,pos,rot=0,fp=R6): return dict(ref=ref,sym='Device:R',fp=fp,value=val,lcsc=lc,pins={'1':a,'2':b},pos=pos,rot=rot)
def C(ref,val,lc,a,b,pos,rot=0,fp=C6): return dict(ref=ref,sym='Device:C',fp=fp,value=val,lcsc=lc,pins={'1':a,'2':b},pos=pos,rot=rot)
drv={'4':'VM','11':'VM','1':'CPL','2':'CPH','3':'VCP','27':'IN1','26':'EN1','25':'IN2','24':'EN2','23':'IN3','22':'EN3','16':'DRV_RST','17':'RUN',
     '12':'ISENSE_F','13':'VREF_OC','5':'PHASE_A','8':'PHASE_B','9':'PHASE_C','6':'ISENSE','7':'ISENSE','10':'ISENSE','15':'V3P3','18':'DRV_FAULT','19':'OC_FAULT',
     '14':'GND','20':'GND','28':'GND','29':'GND','21':None}
mcu={str(i):None for i in range(1,33)}
mcu.update({'3':'GND','5':'GND','21':'GND','4':'+5V','6':'+5V','18':'+5V','20':'AREF','32':'OC_FAULT','1':'DRV_FAULT','10':'IN1','9':'IN2','13':'IN3',
  '12':'EN1','11':'EN2','2':'EN3','23':'HALL_A','24':'HALL_B','25':'HALL_C','19':'SPEED','26':'RUN','14':'DRV_RST','27':'LED_FLT','15':'MOSI','16':'MISO','17':'SCK','29':'RESET'})
parts=[
 dict(ref='U1',sym='board_lib:DRV8313',fp=FP_DRV,value='DRV8313PWPR',lcsc='C92482',pins=drv,pos=(30,40),rot=0),
 dict(ref='U2',sym='MCU_Microchip_ATmega:ATmega328P-A',fp='Package_QFP:TQFP-32_7x7mm_P0.8mm',value='ATmega328P-AU',lcsc='C14877',pins=mcu,pos=(50,62),rot=0),
 dict(ref='U3',sym='Regulator_Linear:L7805',fp='Package_TO_SOT_SMD:TO-252-2',value='L78M05CDT',lcsc='C55509',pins={'1':'VM','2':'GND','3':'+5V'},pos=(22,72),rot=0),
 dict(ref='J1',sym='Connector_Generic:Conn_01x02',fp='TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal',value='12-24V IN',lcsc='C474952',pins={'1':'VIN_RAW','2':'GND'},pos=(5,8),rot=90,tht=True),
 dict(ref='F1',sym='Device:Polyfuse',fp='Fuse:Fuse_1812_4532Metric',value='1.5A hold',lcsc='C702823',pins={'1':'VIN_RAW','2':'VIN_F'},pos=(14,6),rot=0),
 dict(ref='D1',sym='Device:D_Schottky',fp='Diode_SMD:D_SMA',value='SS34',lcsc='C8678',pins={'2':'VIN_F','1':'VM'},pos=(22,6),rot=180),
 dict(ref='D2',sym='Device:D_TVS',fp='Diode_SMD:D_SMB',value='SMBJ26A',lcsc='C123820',pins={'1':'VM','2':'GND'},pos=(30,10),rot=90),
 dict(ref='C1',sym='Device:C_Polarized',fp='Capacitor_SMD:CP_Elec_8x10',value='100uF 50V',lcsc='C970687',pins={'1':'VM','2':'GND'},pos=(40,10),rot=90),
 C('C2','100nF 50V','C14663','VM','GND',(24.5,33),90), C('C3','100nF 50V','C14663','VM','GND',(24.5,45),90),
 C('C4','10nF 50V','C57112','CPL','CPH',(22,37),90), C('C5','100nF 50V','C14663','VCP','VM',(20,40),90),
 C('C6','1uF','C15849','V3P3','GND',(35.5,47),90),
 R('R1','0.1R 1%','C25334','ISENSE','GND',(38,30),90,'Resistor_SMD:R_1206_3216Metric'),
 R('R2','1k','C21190','ISENSE','ISENSE_F',(38,36),90), C('C7','1nF','C163508','ISENSE_F','GND',(40,36),90),
 R('R3','33k','C4216','V3P3','VREF_OC',(40,42),90), R('R4','1k','C21190','VREF_OC','GND',(42,42),90),
 R('R5','10k','C25804','V3P3','DRV_FAULT',(36,52),0), R('R6','10k','C25804','V3P3','OC_FAULT',(40,52),0),
 R('R7','10k','C25804','RUN','GND',(20,52),90),
 dict(ref='J2',sym='Connector_Generic:Conn_01x03',fp='Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',value='MOTOR A B C',lcsc='C124376',pins={'1':'PHASE_A','2':'PHASE_B','3':'PHASE_C'},pos=(4,35),tht=True),
 dict(ref='J3',sym='Connector_Generic:Conn_01x05',fp='Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical',value='HALL 5V GND A B C',lcsc='C124379',pins={'1':'+5V','2':'GND','3':'HALL_A','4':'HALL_B','5':'HALL_C'},pos=(64,40),tht=True),
 R('R8','4.7k','C23162','+5V','HALL_A',(58,40),0), R('R9','4.7k','C23162','+5V','HALL_B',(58,43),0), R('R10','4.7k','C23162','+5V','HALL_C',(58,46),0),
 dict(ref='J4',sym='Connector_Generic:Conn_01x02',fp='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',value='RUN SW',lcsc='C124375',pins={'1':'+5V','2':'RUN'},pos=(4,52),tht=True),
 dict(ref='J5',sym='Connector_Generic:Conn_02x03_Odd_Even',fp='Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical',value='AVR-ISP',lcsc='C65114',pins={'1':'MISO','2':'+5V','3':'SCK','4':'MOSI','5':'RESET','6':'GND'},pos=(60,78),rot=90,tht=True),
 R('R11','10k','C25804','+5V','RESET',(58,70),90),
 dict(ref='RV1',sym='Device:R_Potentiometer',fp='Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical',value='10k SPEED',lcsc='C34846',pins={'1':'+5V','2':'SPEED','3':'GND'},pos=(36,80),rot=0,tht=True),
 C('C8','100nF','C14663','SPEED','GND',(42,74),90),
 R('R12','1k','C21190','LED_FLT','LED_A',(60,58),90),
 dict(ref='D3',sym='Device:LED',fp='LED_SMD:LED_0603_1608Metric',value='FAULT red',lcsc='C2286',pins={'2':'LED_A','1':'GND'},pos=(62,62),rot=90),
 C('C9','100nF','C14663','+5V','GND',(44,56),90), C('C10','100nF','C14663','+5V','GND',(56,62),90), C('C11','100nF','C14663','AREF','GND',(44,66),90),
 C('C12','100nF 50V','C14663','VM','GND',(14,64),90), C('C13','10uF','C15850','+5V','GND',(28,72),90,'Capacitor_SMD:C_0805_2012Metric'),
 dict(ref='#FLG01',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'VIN_RAW'}),dict(ref='#FLG02',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'GND'}),
 dict(ref='#FLG03',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'VM'}),
]
notes=['DRV8313 3x half-bridge (INx PWM + ENx per phase). Low-side shunt 0.1R -> DRV8313 internal comparator vs 97 mV (33k/1k from 3V3) = ~1 A -> nCOMPO -> ATmega INT0 (PD2).',
 'RUN switch: J4 closes +5V onto nSLEEP (10k pull-down) - driver hardware-disabled when switch open; also read on PC3.',
 'Input: PTC 1.5A -> SS34 series reverse-polarity diode -> VM; SMBJ26A TVS; 100uF 50V bulk. L78M05 DPAK for +5V.']
W={'+5V':0.4,'VIN_RAW':0.8,'VIN_F':0.8,'PHASE_A':0.6,'PHASE_B':0.6,'PHASE_C':0.6,'ISENSE':0.5}
gen.build(D,'Sensored BLDC controller',parts,68,86,layers=4,notes=notes,
 route_kw=dict(g=0.1,margin=0.03,fanout=('GND','VM'),widths=W,order=['IN3','RUN','EN3','IN2','EN2','IN1','EN1','ISENSE','PHASE_A','PHASE_B','PHASE_C']),
 zones=[('GND','In1'),('VM','In2'),('GND','B')],track=0.2,clr=0.15,prolimits=(0.15,0.15),limit=500000,
 texts=[('PWR + -',4,2,0.8),('HALL',64,36,0.8),('RUN',4,49,0.8),('A B C',8,33,0.8)])
