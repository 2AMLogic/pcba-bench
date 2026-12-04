import sys; sys.path.insert(0,'tools'); import gen
R='Resistor_SMD:R_0603_1608Metric'
pairs=[(0,1),(1,0),(0,2),(2,0),(0,3),(3,0),(1,2),(2,1),(1,3)]
parts=[
 dict(ref='U1',sym='MCU_Microchip_ATtiny:ATtiny85-20S',fp='Package_SO:SOIC-8_5.3x5.3mm_P1.27mm',value='ATtiny85-20SU',lcsc='C31540447',
      pins={'1':'RESET','2':'PB3','3':'PB4_NC','4':'GND','5':'MOSI_PB0','6':'MISO_PB1','7':'SCK_PB2','8':'VCC'},pos=(20,30),rot=0),
 dict(ref='C1',sym='Device:C',fp='Capacitor_SMD:C_0603_1608Metric',value='100nF',lcsc='C14663',pins={'1':'VCC','2':'GND'},pos=(26.5,30),rot=90),
 dict(ref='C2',sym='Device:C',fp='Capacitor_SMD:C_0805_2012Metric',value='10uF',lcsc='C15850',pins={'1':'VCC','2':'GND'},pos=(8,40),rot=90),
 dict(ref='R5',sym='Device:R',fp=R,value='10k',lcsc='C25804',pins={'1':'VCC','2':'RESET'},pos=(13.5,30),rot=90),
 dict(ref='J1',sym='Connector_Generic:Conn_01x02',fp='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',value='PWR 3.3-5V',lcsc='C124375',pins={'1':'VCC','2':'GND'},pos=(4,38),tht=True),
 dict(ref='J2',sym='Connector_Generic:Conn_02x03_Odd_Even',fp='Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical',value='AVR-ISP',lcsc='C65114',
      pins={'1':'MISO_PB1','2':'VCC','3':'SCK_PB2','4':'MOSI_PB0','5':'RESET','6':'GND'},pos=(28,37.5),tht=True),
]
mcu=['MOSI_PB0','MISO_PB1','SCK_PB2','PB3']
for i in range(4):
    parts.append(dict(ref=f'R{i+1}',sym='Device:R',fp=R,value='330',lcsc='C23138',pins={'1':mcu[i],'2':f'LINE{i}'},pos=(12+i*5,22),rot=90))
for k,(a,c) in enumerate(pairs):
    r,col=divmod(k,3)
    parts.append(dict(ref=f'D{k+1}',sym='Device:LED',fp='LED_SMD:LED_0805_2012Metric',value='Red',lcsc='C84256',pins={'2':f'LINE{a}','1':f'LINE{c}'},pos=(13+col*7,5+r*5.5),rot=0))
parts+= [dict(ref='#FLG01',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'VCC'}),
 dict(ref='#FLG02',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'GND'})]
notes=['Charlieplex: LINEn = MCU pin via 330R. LED Dk anode/cathode lines: '+', '.join(f'D{k+1}:L{a}->L{c}' for k,(a,c) in enumerate(pairs)),
       'Peak LED current = (5V-2.0V)/(2*330R) = 4.5 mA. ISP shares PB0/PB1/PB2; 330R series isolate matrix from ISP lines.']
gen.build('deliverables/02-charlieplex-led','Charlieplexed 3x3 LED grid',parts,36,44,notes=notes,
 texts=[('VCC',1.6,35.5,0.8),('GND',1.6,43,0.8),('ISP',28,34,0.8),('1',24.8,37.5,0.8)],zones=[('GND','B')],
 route_kw=dict(order=['VCC','RESET','MOSI_PB0','MISO_PB1','SCK_PB2','PB3','LINE0','LINE1','LINE2','LINE3','GND']))
