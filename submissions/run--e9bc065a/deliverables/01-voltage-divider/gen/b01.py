import sys; sys.path.insert(0,'tools'); import gen
H='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical'
parts=[
 dict(ref='J1',sym='Connector_Generic:Conn_01x02',fp=H,value='VIN 5V',lcsc='C124375',pins={'1':'VIN','2':'GND'},pos=(4,10),tht=True),
 dict(ref='J2',sym='Connector_Generic:Conn_01x02',fp=H,value='VOUT',lcsc='C124375',pins={'1':'VOUT','2':'GND'},pos=(24,10),tht=True),
 dict(ref='R1',sym='Device:R',fp='Resistor_SMD:R_0603_1608Metric',value='10k 1%',lcsc='C25804',pins={'1':'VIN','2':'VOUT'},pos=(14,8),rot=0),
 dict(ref='R2',sym='Device:R',fp='Resistor_SMD:R_0603_1608Metric',value='10k 1%',lcsc='C25804',pins={'1':'VOUT','2':'GND'},pos=(14,14),rot=90),
 dict(ref='#FLG01',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'VIN'}),
 dict(ref='#FLG02',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'GND'}),
]
gen.build('deliverables/01-voltage-divider','Voltage divider 1:2',parts,28,20,track=0.3,clr=0.2,prolimits=(0.3,0.2),
 texts=[('VIN',4,5.5,0.8),('GND',4,15.5,0.8),('OUT',24,5.5,0.8),('GND',24,15.5,0.8),('1',1.8,10,0.8),('1',21.8,10,0.8)],zones=[('GND','B')])
