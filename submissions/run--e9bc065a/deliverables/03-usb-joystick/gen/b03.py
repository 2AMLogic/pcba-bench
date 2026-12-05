import sys; sys.path.insert(0,'tools'); import gen
R6='Resistor_SMD:R_0603_1608Metric'; C6='Capacitor_SMD:C_0603_1608Metric'
def R(ref,val,lc,a,b,pos,rot=0): return dict(ref=ref,sym='Device:R',fp=R6,value=val,lcsc=lc,pins={'1':a,'2':b},pos=pos,rot=rot)
def C(ref,val,lc,a,b,pos,rot=0,fp=C6): return dict(ref=ref,sym='Device:C',fp=fp,value=val,lcsc=lc,pins={'1':a,'2':b},pos=pos,rot=rot)
mcu={'1':None,'2':'+5V','3':'MCU_DM','4':'MCU_DP','5':'GND','6':'UCAP','7':'+5V','8':None,'9':'SCK','10':'MOSI','11':'MISO','12':None,
 '13':'RESET','14':'+5V','15':'GND','16':'XTAL2','17':'XTAL1','18':None,'19':None,'20':None,'21':None,'22':None,'23':'GND','24':'+5V',
 '25':'BTN1','26':'BTN2','27':'BTN3','28':'BTN4','29':'JOY_SW','30':None,'31':None,'32':None,'33':'HWB','34':'+5V','35':'GND',
 '36':None,'37':None,'38':None,'39':None,'40':'ADC_Y','41':'ADC_X','42':'AREF','43':'GND','44':'+5V'}
usb={'A1':'GND','A12':'GND','B1':'GND','B12':'GND','A4':'VBUS','A9':'VBUS','B4':'VBUS','B9':'VBUS','A5':'CC1','B5':'CC2',
     'A6':'USB_DP','B6':'USB_DP','A7':'USB_DM','B7':'USB_DM','SH':'GND'}
parts=[
 dict(ref='U1',sym='MCU_Microchip_ATmega:ATmega32U4-A',fp='Package_QFP:TQFP-44_10x10mm_P0.8mm',value='ATmega32U4-AU',lcsc='C44854',pins=mcu,pos=(32,22),rot=0),
 dict(ref='J1',sym='Connector:USB_C_Receptacle_USB2.0_14P',fp='Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12',value='USB-C',lcsc='C165948',pins=usb,pos=(3.6,22.05),rot=270),
 dict(ref='F1',sym='Device:Polyfuse',fp='Fuse:Fuse_1812_4532Metric',value='mSMD020 0.2A',lcsc='C70107',pins={'1':'VBUS','2':'+5V'},pos=(12,11),rot=0),
 dict(ref='U2',sym='Power_Protection:USBLC6-2SC6',fp='Package_TO_SOT_SMD:SOT-23-6',value='USBLC6-2SC6',lcsc='C7519',pins={'1':'USB_DP','6':'USB_DP','3':'USB_DM','4':'USB_DM','2':'GND','5':'VBUS'},pos=(13,22),rot=0),
 R('R1','22','C23345','USB_DP','MCU_DP',(19,21.2)), R('R2','22','C23345','USB_DM','MCU_DM',(19,22.8)),
 R('R3','5.1k','C23186','CC1','GND',(10,27),90), R('R4','5.1k','C23186','CC2','GND',(11.6,27),90),
 C('C1','4.7uF','C19666','+5V','GND',(17,11),90),
 C('C2','100nF','C14663','+5V','GND',(24.3,17),90), C('C3','100nF','C14663','+5V','GND',(40,15.5),0),
 C('C4','100nF','C14663','+5V','GND',(40,28.8),0), C('C5','100nF','C14663','+5V','GND',(24.3,28.5),90),
 C('C6','1uF','C15849','UCAP','GND',(24,23.6),90), C('C7','100nF','C14663','AREF','GND',(40.3,23),90),
 dict(ref='Y1',sym='Device:Crystal_GND24',fp='Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm',value='8MHz',lcsc='C57131',pins={'1':'XTAL1','3':'XTAL2','2':'GND','4':'GND'},pos=(30,33),rot=0),
 C('C8','22pF','C1653','XTAL1','GND',(26.5,34),90), C('C9','22pF','C1653','XTAL2','GND',(33.5,34),90),
 R('R5','10k','C25804','+5V','RESET',(22,30),90), R('R6','10k','C25804','HWB','GND',(36,10),90),
 dict(ref='SW5',sym='Switch:SW_Push',fp='Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A',value='RESET',lcsc='C318884',pins={'1':'RESET','2':'GND'},pos=(16,35),rot=0),
 dict(ref='J3',sym='Connector_Generic:Conn_02x03_Odd_Even',fp='Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical',value='AVR-ISP',lcsc='C65114',
      pins={'1':'MISO','2':'+5V','3':'SCK','4':'MOSI','5':'RESET','6':'GND'},pos=(22,4),rot=90,tht=True),
 dict(ref='J2',sym='Connector_Generic:Conn_01x05',fp='Connector_JST:JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical',value='JOYSTICK XH-5',lcsc='C157991',
      pins={'1':'+5V','2':'GND','3':'JOY_X','4':'JOY_Y','5':'JOY_SW'},pos=(62,14),rot=270,tht=True),
 R('R7','1k','C21190','JOY_X','ADC_X',(52,16),0), R('R8','1k','C21190','JOY_Y','ADC_Y',(52,20),0),
 C('C10','100nF','C14663','ADC_X','GND',(48,16),0), C('C11','100nF','C14663','ADC_Y','GND',(48,20),0),
 R('R9','10k','C25804','+5V','JOY_SW',(55,27),90),
]
for i in range(4):
    x=34+i*8
    parts.append(dict(ref=f'SW{i+1}',sym='Switch:SW_Push',fp='Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A',value=f'BTN{i+1}',lcsc='C318884',pins={'1':f'BTN{i+1}','2':'GND'},pos=(x+4,38),rot=0))
    parts.append(R(f'R{10+i}','10k','C25804','+5V',f'BTN{i+1}',(x+3,31.5),0))
parts+=[dict(ref='#FLG01',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'VBUS'}),dict(ref='#FLG02',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'GND'}),
 dict(ref='#FLG03',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'+5V'})]
notes=['ATmega32U4 @ 8 MHz crystal (valid down to 2.7 V), bus powered via 0.2 A PTC. CC1/CC2 5.1k Rd -> USB-C sink.',
       'Joystick X/Y: 1k + 100nF RC (fc=1.6 kHz) into ADC0/ADC1. Buttons/joystick SW: 10k pull-ups, switch to GND.']
gen.build('deliverables/03-usb-joystick','USB HID joystick controller',parts,66,44,layers=4,notes=notes,
 route_kw=dict(g=0.1,margin=0.05,fanout=('GND','+5V'),order=['USB_DP','USB_DM','MCU_DP','MCU_DM','XTAL1','XTAL2','CC1','CC2','VBUS']),
 zones=[('GND','In1'),('+5V','In2'),('GND','B'),('GND','F')],track=0.2,clr=0.15,prolimits=(0.15,0.15),
 texts=[('JOY 1=5V 2=GND 3=X 4=Y 5=SW',48,4,0.8),('ISP',15,4,0.8),('RST',16,30.5,0.8)])
