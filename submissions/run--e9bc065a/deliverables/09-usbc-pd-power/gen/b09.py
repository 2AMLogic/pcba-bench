import sys; sys.path.insert(0,'tools'); import gen
R6='Resistor_SMD:R_0603_1608Metric'; C6='Capacitor_SMD:C_0603_1608Metric'; C12='Capacitor_SMD:C_1206_3216Metric'
def R(ref,val,lc,a,b,pos,rot=0,fp=R6): return dict(ref=ref,sym='Device:R',fp=fp,value=val,lcsc=lc,pins={'1':a,'2':b},pos=pos,rot=rot)
def C(ref,val,lc,a,b,pos,rot=0,fp=C6): return dict(ref=ref,sym='Device:C',fp=fp,value=val,lcsc=lc,pins={'1':a,'2':b},pos=pos,rot=rot)
usb={'A1':'GND','A12':'GND','B1':'GND','B12':'GND','A4':'VBUS','A9':'VBUS','B4':'VBUS','B9':'VBUS','A5':'CC1','B5':'CC2','SH':'GND'}
stu={'1':'CC1','2':'CC1','3':None,'4':'CC2','5':'CC2','6':'GND','7':'SCL','8':'SDA','9':None,'10':'GND','11':None,'12':'GND','13':'GND',
     '14':None,'15':None,'16':'EN_SNK','17':None,'18':'VBUS_F','19':'PD_ALERT','20':None,'21':'VREG_1V2','22':'GND','23':'VREG_2V7','24':'VBUS_F','25':'GND'}
parts=[
 dict(ref='J1',sym='Connector:USB_C_Receptacle_USB2.0_14P',fp='Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12',value='USB-C PD in',lcsc='C165948',pins=usb,pos=(3.6,22.05),rot=270),
 dict(ref='F1',sym='Device:Polyfuse',fp='Fuse:Fuse_1812_4532Metric',value='1.5A hold 33V',lcsc='C702823',pins={'1':'VBUS','2':'VBUS_F'},pos=(13,10),rot=0),
 dict(ref='U1',sym='Interface_USB:STUSB4500QTR',fp='Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm',value='STUSB4500QTR',lcsc='C2678061',pins=stu,pos=(16.05,30.05),rot=0),
 C('C1','1uF 50V','C15849','VBUS_F','GND',(12,30),90), C('C2','1uF','C15849','VREG_1V2','GND',(20.5,33.5),90), C('C3','1uF','C15849','VREG_2V7','GND',(20.5,27),90),
 dict(ref='Q1',sym='Transistor_FET:AO3401A',fp='Package_TO_SOT_SMD:SOT-23',value='AO3401A',lcsc='C15127',pins={'1':'GATE','2':'VBUS_F','3':'VIN_SW'},pos=(20,10),rot=0),
 R('R1','100k','C25803','VBUS_F','GATE',(19,6),0), R('R2','100k','C25803','GATE','EN_SNK',(21.5,24),90),
 C('C4','10uF 25V','C9807','VIN_SW','GND',(25,10),90,C12), C('C5','10uF 25V','C9807','VIN_SW','GND',(29.5,6.2),0,C12),
 dict(ref='U3',sym='Regulator_Switching:TPS54302',fp='Package_TO_SOT_SMD:SOT-23-6',value='TPS54302DDCR',lcsc='C311983',
      pins={'1':'GND','2':'SW','3':'VIN_SW','4':'FB','5':'BUCK_EN','6':'BOOT'},pos=(30,12),rot=0),
 C('C6','100nF','C14663','BOOT','SW',(33.5,9),0),
 R('R3','100k','C25803','VIN_SW','BUCK_EN',(27,17),90), R('R4','12k','C22790','BUCK_EN','GND',(25,17),90),
 R('R5','22k','C31850','V5_BUCK','FB',(33,18),90), R('R6','3k','C4211','FB','GND',(31,18),90),
 dict(ref='L1',sym='Device:L',fp='Inductor_SMD:L_Bourns_SRP7028A_7.3x6.6mm',value='10uH SRP7028A',lcsc='C2687402',pins={'1':'SW','2':'V5_BUCK'},pos=(40,10),rot=0),
 C('C7','22uF 25V','C12891','V5_BUCK','GND',(46,7),90,C12), C('C8','22uF 25V','C12891','V5_BUCK','GND',(49,7),90,C12), C('C9','22uF 25V','C12891','V5_BUCK','GND',(52,7),90,C12),
 R('R7','10mR 1W','C105366','V5_BUCK','VOUT',(48,16),90,'Resistor_SMD:R_2512_6332Metric'),
 R('R8','10R','C22859','V5_BUCK','SENSE_P',(44.3,15.8),90), R('R9','10R','C22859','VOUT','SENSE_N',(44.3,20.8),90),
 C('C10','100nF','C14663','SENSE_P','SENSE_N',(42,17.3),90),
 dict(ref='U2',sym='Sensor_Energy:INA226',fp='Package_SO:MSOP-10_3x3mm_P0.5mm',value='INA226AIDGSR',lcsc='C49851',
      pins={'1':'GND','2':'GND','3':'MON_ALERT','4':'SDA','5':'SCL','6':'+3V3','7':'GND','8':'VOUT','9':'SENSE_N','10':'SENSE_P'},pos=(42,33),rot=0),
 C('C11','100nF','C14663','+3V3','GND',(38,33),90),
 dict(ref='J2',sym='Connector_Generic:Conn_01x02',fp='TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal',value='5V 3A OUT',lcsc='C474952',
      pins={'1':'VOUT','2':'GND'},pos=(56,24),rot=90,tht=True),
 R('R10','1k','C21190','VOUT','LED_A',(52,33),0),
 dict(ref='D1',sym='Device:LED',fp='LED_SMD:LED_0603_1608Metric',value='Green',lcsc='C2286',pins={'2':'LED_A','1':'GND'},pos=(52,36),rot=180),
 dict(ref='U4',sym='Regulator_Linear:L78L33_SOT89',fp='Package_TO_SOT_SMD:SOT-89-3',value='L78L33ACUTR',lcsc='C14170',pins={'1':'+3V3','2':'GND','3':'VBUS_F'},pos=(28,30),rot=0),
 C('C12','1uF 50V','C15849','VBUS_F','GND',(24,33),90), C('C13','1uF','C15849','+3V3','GND',(32,33),90),
 R('R11','4.7k','C23162','+3V3','SCL',(34,24),90), R('R12','4.7k','C23162','+3V3','SDA',(36,24),90),
 R('R13','10k','C25804','+3V3','PD_ALERT',(38,24),90), R('R14','10k','C25804','+3V3','MON_ALERT',(40,24),90),
 dict(ref='J3',sym='Connector_Generic:Conn_01x06',fp='Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical',value='TELEMETRY',lcsc='C124380',
      pins={'1':'GND','2':'SCL','3':'SDA','4':'+3V3','5':'PD_ALERT','6':'MON_ALERT'},pos=(24,41),rot=270,tht=True),
 dict(ref='#FLG01',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'VBUS'}),dict(ref='#FLG03',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'VBUS_F'}),dict(ref='#FLG04',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'VIN_SW'}),dict(ref='#FLG02',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'GND'}),
]
notes=['STUSB4500 default NVM (PDO2 15V, PDO3 20V). VBUS_EN_SNK drives P-FET Q1 (load switch). Buck EN divider 100k/12k: EN=0.54V@5V (off), 1.53V@14.25V (on).',
 'TPS54302 5V/3A, FB 22k/3k -> 4.97V. 10mR Kelvin shunt R7 -> INA226 (0x40). 3V3 from L78L33 on VBUS_F. Telemetry J3: GND SCL SDA 3V3 PD_ALERT MON_ALERT']
W={'VBUS':1.0,'VBUS_F':0.8,'VIN_SW':1.0,'SW':1.0,'V5_BUCK':1.5,'VOUT':1.5}
B,f=gen.build('deliverables/09-usbc-pd-power','USB-C PD to 5V 3A supply',parts,60,46,layers=4,notes=notes,
 route_kw=dict(g=0.1,margin=0.03,fanout=('GND',),widths=W,order=['SENSE_N','SENSE_P','MON_ALERT','EN_SNK','VREG_1V2','VREG_2V7','EN_SNK','CC1','CC2','SDA','SCL','PD_ALERT','+3V3','SW','VIN_SW','V5_BUCK','VOUT','VBUS','VBUS_F','BOOT','FB','SENSE_P','SENSE_N']),
 zones=[('GND','In1'),('GND','In2'),('GND','B'),('GND','F')],track=0.2,clr=0.15,prolimits=(0.15,0.15),limit=200000,
 texts=[('VOUT',51,20,0.8),('GND',51,30,0.8),('GND SCL SDA 3V3 PDA MONA',30,44.6,0.7)])
print('narrowed', B.narrowed)
