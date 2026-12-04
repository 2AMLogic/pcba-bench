import sys; sys.path.insert(0,'tools'); import gen
R6='Resistor_SMD:R_0603_1608Metric'; C6='Capacitor_SMD:C_0603_1608Metric'
def R(ref,val,lc,a,b,pos,rot=0): return dict(ref=ref,sym='Device:R',fp=R6,value=val,lcsc=lc,pins={'1':a,'2':b},pos=pos,rot=rot)
def C(ref,val,lc,a,b,pos,rot=0,fp=C6): return dict(ref=ref,sym='Device:C',fp=fp,value=val,lcsc=lc,pins={'1':a,'2':b},pos=pos,rot=rot)
mcu={str(i):None for i in range(1,49)}
mcu.update({'1':'+3V3','2':'LED_K','5':'OSC_IN','6':'OSC_OUT','7':'NRST','8':'GND','9':'VDDA','20':'BOOT1','23':'GND','24':'+3V3','34':'SWDIO','35':'GND','36':'+3V3','37':'SWCLK','39':'SWO','44':'BOOT0','47':'GND','48':'+3V3'})
usb={'A1':'GND','A12':'GND','B1':'GND','B12':'GND','A4':'VBUS','A9':'VBUS','B4':'VBUS','B9':'VBUS','A5':'CC1','B5':'CC2','SH':'GND'}
MX,MY=31.05,18.05
parts=[
 dict(ref='U1',sym='MCU_ST_STM32F1:STM32F103C8Tx',fp='Package_QFP:LQFP-48_7x7mm_P0.5mm',value='STM32F103C8T6',lcsc='C8734',pins=mcu,pos=(MX,MY),rot=0),
 dict(ref='J1',sym='Connector:USB_C_Receptacle_USB2.0_14P',fp='Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12',value='USB-C (power)',lcsc='C165948',pins=usb,pos=(3.6,18.05),rot=270),
 R('R1','5.1k','C23186','CC1','GND',(10.5,11),90), R('R2','5.1k','C23186','CC2','GND',(11,25),90),
 dict(ref='U2',sym='Regulator_Linear:AMS1117-3.3',fp='Package_TO_SOT_SMD:SOT-223-3_TabPin2',value='AMS1117-3.3',lcsc='C6186',pins={'1':'GND','2':'+3V3','3':'VBUS'},pos=(16,6),rot=0),
 C('C1','10uF','C15850','VBUS','GND',(10,4),90,'Capacitor_SMD:C_0805_2012Metric'),
 C('C2','22uF','C12891','+3V3','GND',(22.5,5),90,'Capacitor_SMD:C_1206_3216Metric'),
 C('C3','100nF','C14663','+3V3','GND',(24.6,13.5),90), C('C4','100nF','C14663','+3V3','GND',(36.5,13),0),
 C('C5','100nF','C14663','+3V3','GND',(36,23.5),90), C('C6','100nF','C14663','+3V3','GND',(27.5,24.5),0),
 C('C7','100nF','C14663','VDDA','GND',(24.5,21),90), C('C8','1uF','C15849','VDDA','GND',(22.5,21),90),
 dict(ref='FB1',sym='Device:FerriteBead_Small',fp='Inductor_SMD:L_0603_1608Metric',value='BLM18PG221',lcsc='C80165',pins={'1':'+3V3','2':'VDDA'},pos=(22,17.5),rot=90),
 dict(ref='Y1',sym='Device:Crystal_GND24',fp='Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm',value='8MHz',lcsc='C57131',pins={'1':'OSC_IN','3':'OSC_OUT','2':'GND','4':'GND'},pos=(20,28),rot=0),
 C('C9','20pF','C1648','OSC_IN','GND',(17,28),90), C('C10','20pF','C1648','OSC_OUT','GND',(23,28),90),
 R('R3','10k','C25804','BOOT0','GND',(37,26.5),90), R('R4','10k','C25804','BOOT1','GND',(31,28),90),
 C('C11','100nF','C14663','NRST','GND',(25,31),0),
 dict(ref='SW1',sym='Switch:SW_Push',fp='Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A',value='RESET',lcsc='C318884',pins={'1':'NRST','2':'GND'},pos=(10.5,32),rot=0),
 R('R5','1k','C21190','+3V3','LED_A',(40,6),0),
 dict(ref='D1',sym='Device:LED',fp='LED_SMD:LED_0603_1608Metric',value='Red',lcsc='C2286',pins={'2':'LED_A','1':'LED_K'},pos=(40,9),rot=0),
 dict(ref='J2',sym='Connector_Generic:Conn_01x06',fp='Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical',value='SWD',lcsc='C124380',
      pins={'1':'+3V3','2':'SWCLK','3':'GND','4':'SWDIO','5':'NRST','6':'SWO'},pos=(55,11.7),rot=0,tht=True),
 dict(ref='#FLG01',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'VBUS'}),dict(ref='#FLG02',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'GND'}),
 dict(ref='#FLG03',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'VDDA'}),
]
notes=['USB-C power only (CC1/CC2 5.1k Rd). AMS1117-3.3 LDO. PC13 LED active-low. SWD 1x6: 1 3V3, 2 SWCLK, 3 GND, 4 SWDIO, 5 NRST, 6 SWO']
gen.build('deliverables/04-stm32-devboard','STM32F103C8 dev board',parts,58,38,layers=2,notes=notes,
 route_kw=dict(g=0.1,margin=0.03,fanout=('GND',),widths={'VBUS':0.6,'+3V3':0.3},order=['OSC_IN','OSC_OUT','SWDIO','SWCLK','SWO','NRST','VBUS','VDDA','+3V3']),
 zones=[('GND','B'),('GND','F')],track=0.2,clr=0.15,prolimits=(0.15,0.15),
 texts=[('1:3V3 2:CLK 3:GND',49,25,0.7),('4:DIO 5:RST 6:SWO',49,26.5,0.7),('SWD',55,8.5,0.8),('PC13',40,11.5,0.7)])
