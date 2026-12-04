import sys; sys.path.insert(0,'tools'); import gen
R6='Resistor_SMD:R_0603_1608Metric'; C6='Capacitor_SMD:C_0603_1608Metric'
def R(ref,val,lc,a,b,pos,rot=0,fp=R6): return dict(ref=ref,sym='Device:R',fp=fp,value=val,lcsc=lc,pins={'1':a,'2':b},pos=pos,rot=rot)
def C(ref,val,lc,a,b,pos,rot=0,fp=C6): return dict(ref=ref,sym='Device:C',fp=fp,value=val,lcsc=lc,pins={'1':a,'2':b},pos=pos,rot=rot)
adc={'1':'AVDD','2':'GND','3':'AIN0P','4':'AIN0N','5':'AIN1N','6':'AIN1P','7':'AIN2P','8':'AIN2N','9':'AIN3N','10':'AIN3P',
     '11':'SYNC_RST','12':'CS','13':'DRDY','14':'SCLK','15':'DOUT','16':'DIN','17':'CLKIN','18':'ADC_CAP','19':'GND','20':'+3V3D'}
pico={str(i):None for i in range(1,41)}
for g in ('3','8','13','18','23','28','38'): pico[g]='GND'
pico.update({'21':'DOUT','22':'CS','24':'SCLK','25':'DIN','26':'DRDY','27':'SYNC_RST','36':'+3V3D','40':'VBUS'})
parts=[
 dict(ref='U1',sym='Analog_ADC:ADS131M04xPW',fp='Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm',value='ADS131M04IPWR',lcsc='C2862562',pins=adc,pos=(36,30),rot=0),
 C('C1','100nF','C14663','AVDD','GND',(31,22.5),0), C('C2','1uF','C15849','AVDD','GND',(31,20.5),0),
 C('C3','100nF','C14663','+3V3D','GND',(41,22.5),0), C('C4','1uF','C15849','+3V3D','GND',(41,20.5),0),
 C('C5','220nF','C160828','ADC_CAP','GND',(41,25),0),
 dict(ref='U2',sym='Regulator_Linear:LP5907MFX-3.3',fp='Package_TO_SOT_SMD:SOT-23-5',value='LP5907MFX-3.3',lcsc='C80670',pins={'1':'VBUS','2':'GND','3':'VBUS','4':None,'5':'AVDD'},pos=(36,14),rot=0),
 C('C6','1uF','C15849','VBUS','GND',(32,14),90), C('C7','1uF','C15849','AVDD','GND',(40,14),90),
 dict(ref='X1',sym='Oscillator:ASE-xxxMHz',fp='Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm',value='8.192MHz',lcsc='C7425393',pins={'1':'+3V3D','2':'GND','3':'OSC_OUT','4':'+3V3D'},pos=(33,46),rot=0),
 C('C8','100nF','C14663','+3V3D','GND',(29,46),0), R('R17','33','C23140','OSC_OUT','CLKIN',(37,42),0),
 dict(ref='U3',sym='MCU_Module:RaspberryPi_Pico',fp='Module:RaspberryPi_Pico_Common_THT',value='Raspberry Pi Pico',lcsc='C7203002',pins=pico,pos=(79.4,52.5),rot=180,tht=True),
]
for k in range(4):
    y=9+k*12; P=f'IN{k}_P'; N=f'IN{k}_N'; AP=f'AIN{k}P'; AN=f'AIN{k}N'
    parts += [
     dict(ref=f'J{k+1}',sym='Connector_Generic:Conn_01x03',fp='Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',value=f'CH{k} IN (P,N,GND)',lcsc='C124376',pins={'1':P,'2':N,'3':'GND'},pos=(3,y-2.54),tht=True),
     R(f'R{2*k+1}','1k 1%','C21190',P,AP,(10,y-2.5),0), R(f'R{2*k+2}','1k 1%','C21190',N,AN,(10,y+0.5),0),
     dict(ref=f'D{2*k+1}',sym='Diode:BAV99',fp='Package_TO_SOT_SMD:SOT-23',value='BAV99',lcsc='C2500',pins={'1':'GND','2':'AVDD','3':AP},pos=(15,y-4),rot=0),
     dict(ref=f'D{2*k+2}',sym='Diode:BAV99',fp='Package_TO_SOT_SMD:SOT-23',value='BAV99',lcsc='C2500',pins={'1':'GND','2':'AVDD','3':AN},pos=(15,y+2.5),rot=0),
     C(f'C{10+3*k}','1nF C0G','C163508',AP,'GND',(20,y-3),90), C(f'C{11+3*k}','10nF','C57112',AP,AN,(22.5,y-1),90), C(f'C{12+3*k}','1nF C0G','C163508',AN,'GND',(25,y+1),90),
    ]
notes=['ADS131M04 4-ch simultaneous delta-sigma, gain 1: +/-1.2 V differential FS, each input leg 0..+2.4 V (CM 0.6..1.8 V).',
 'Per leg: 1k series (protection+filter) -> BAV99 clamp to AVDD/AGND -> 1nF CM cap; 10nF differential cap. fc_diff=7.6 kHz, fc_cm=159 kHz.',
 'AVDD from dedicated LP5907-3.3 LDO on USB VBUS; DVDD from Pico 3V3. 8.192 MHz CMOS oscillator on CLKIN. SPI0 to Pico GPIO16-21.']
B,f=gen.build('deliverables/08-precision-acquisition','Four-channel precision acquisition',parts,82,56,layers=4,notes=notes,
 route_kw=dict(g=0.1,margin=0.03,fanout=('GND','+3V3D'),order=['SCLK','DRDY','DIN','DOUT','CS','SYNC_RST','CLKIN','OSC_OUT']),
 zones=[('GND','In1'),('GND','B'),('+3V3D','In2')],track=0.2,clr=0.15,prolimits=(0.15,0.15),limit=700000,
 texts=[('ANALOG',18,53,1.2),('CH0',3,3,0.8),('CH1',3,15,0.8),('CH2',3,27,0.8),('CH3',3,39,0.8)])
