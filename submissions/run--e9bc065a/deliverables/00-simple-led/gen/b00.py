import sys; sys.path.insert(0,'tools'); import gen
parts=[
 dict(ref='J1',sym='Connector_Generic:Conn_01x02',fp='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',value='5V IN',lcsc='C124375',pins={'1':'+5V','2':'GND'},pos=(5,10),rot=0,tht=True),
 dict(ref='R1',sym='Device:R',fp='Resistor_SMD:R_0603_1608Metric',value='330',lcsc='C23138',pins={'1':'+5V','2':'LED_A'},pos=(12,8.5),rot=0),
 dict(ref='D1',sym='Device:LED',fp='LED_SMD:LED_0603_1608Metric',value='Red',lcsc='C2286',pins={'2':'LED_A','1':'GND'},pos=(17,8.5),rot=180),
 dict(ref='#FLG01',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'+5V'}),
 dict(ref='#FLG02',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'GND'}),
]
gen.build('deliverables/00-simple-led','Simple LED indicator',parts,22,17,texts=[('+5V',8.5,9.2,0.8),('GND',8.5,11.8,0.8),('PWR',17,5.5,0.8)],zones=[('GND','B')])
