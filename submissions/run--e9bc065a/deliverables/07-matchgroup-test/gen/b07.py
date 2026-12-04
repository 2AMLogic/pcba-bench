import sys; sys.path.insert(0,'tools'); import gen, sexp
def pinnames(libid):
    sd=gen.lib_symbol(libid); out=[]
    def walk(l, unit=0):
        for e in l:
            if isinstance(e,list):
                if e[0]=='pin': out.append((sexp.find(e,'number')[0][1].strip('"'), sexp.find(e,'name')[0][1].strip('"')))
                else: walk(e)
    walk(sd); return out
FMC={'A0':'PF0','A1':'PF1','A2':'PF2','A3':'PF3','A4':'PF4','A5':'PF5','A6':'PF12','A7':'PF13','A8':'PF14','A9':'PF15','A10':'PG0','A11':'PG1','BA0':'PG4','BA1':'PG5',
 'D0':'PD14','D1':'PD15','D2':'PD0','D3':'PD1','D4':'PE7','D5':'PE8','D6':'PE9','D7':'PE10','D8':'PE11','D9':'PE12','D10':'PE13','D11':'PE14','D12':'PE15','D13':'PD8','D14':'PD9','D15':'PD10',
 'NBL0':'PE0','NBL1':'PE1','SDCLK':'PG8','SDNCAS':'PG15','SDNRAS':'PF11','SDNWE':'PC0','SDCKE0':'PC3','SDNE0':'PC2'}
port2net={v:('MEM_'+k) for k,v in FMC.items()}
port2net.update({'PA13':'SWDIO','PA14':'SWCLK','PB3':'SWO','PA9':'UART_TX','PA10':'UART_RX','PG13':'LED_PASS','PG14':'LED_FAIL'})
mcu={}
for num,name in pinnames('MCU_ST_STM32F4:STM32F429ZGTx'):
    base=name.split('-')[0].split('/')[0]
    if base.startswith('VDDA') or base.startswith('VREF+'): mcu[num]='VDDA'
    elif base.startswith('VDD') or base=='VBAT' or base=='PDR_ON': mcu[num]='+3V3'
    elif base.startswith('VSS'): mcu[num]='GND'
    elif base=='VCAP_1': mcu[num]='VCAP1'
    elif base=='VCAP_2': mcu[num]='VCAP2'
    elif base=='BOOT0': mcu[num]='BOOT0'
    elif base=='NRST': mcu[num]='NRST'
    elif base=='PH0': mcu[num]='HSE_IN'
    elif base=='PH1': mcu[num]='HSE_OUT'
    elif base in port2net: mcu[num]=port2net[base]
    else: mcu[num]=None
ram={}
SD={'~{CS}':'MEM_SDNE0','~{RAS}':'MEM_SDNRAS','~{CAS}':'MEM_SDNCAS','~{WE}':'MEM_SDNWE','CLK':'MEM_SDCLK','CKE':'MEM_SDCKE0','LDQM':'MEM_NBL0','UDQM':'MEM_NBL1','BA0':'MEM_BA0','BA1':'MEM_BA1'}
for num,name in pinnames('Memory_RAM:IS42S16400J-xT'):
    if name.startswith('VDD'): ram[num]='+3V3'
    elif name.startswith('VSS'): ram[num]='GND'
    elif name in SD: ram[num]=SD[name]
    elif name.startswith('DQ') and name[2:].isdigit(): ram[num]='MEM_D'+name[2:]
    elif name.startswith('A') and name[1:].isdigit() and int(name[1:])<=11: ram[num]='MEM_A'+name[1:]
    else: ram[num]=None
print('ram', sorted(set(v for v in ram.values() if v)))
print('mcu mem nets', len([v for v in mcu.values() if v and v.startswith('MEM')]))
R6='Resistor_SMD:R_0603_1608Metric'; C6='Capacitor_SMD:C_0603_1608Metric'
def R(ref,val,lc,a,b,pos,rot=0,fp=R6): return dict(ref=ref,sym='Device:R',fp=fp,value=val,lcsc=lc,pins={'1':a,'2':b},pos=pos,rot=rot)
def C(ref,val,lc,a,b,pos,rot=0,fp=C6): return dict(ref=ref,sym='Device:C',fp=fp,value=val,lcsc=lc,pins={'1':a,'2':b},pos=pos,rot=rot)
parts=[
 dict(ref='U1',sym='MCU_ST_STM32F4:STM32F429ZGTx',fp='Package_QFP:LQFP-144_20x20mm_P0.5mm',value='STM32F429ZGT6',lcsc='C46525',pins=mcu,pos=(30.05,35.05),rot=0),
 dict(ref='U2',sym='Memory_RAM:IS42S16400J-xT',fp='Package_SO:TSOP-II-54_22.2x10.16mm_P0.8mm',value='IS42S16400J-7TLI',lcsc='C2979137',pins=ram,pos=(68,35),rot=90),
 dict(ref='U3',sym='Regulator_Linear:AMS1117-3.3',fp='Package_TO_SOT_SMD:SOT-223-3_TabPin2',value='AMS1117-3.3',lcsc='C6186',pins={'1':'GND','2':'+3V3','3':'+5V'},pos=(10,6),rot=0),
 C('C1','10uF','C15850','+5V','GND',(4,10),90,'Capacitor_SMD:C_0805_2012Metric'), C('C2','22uF','C12891','+3V3','GND',(17,6),90,'Capacitor_SMD:C_1206_3216Metric'),
 dict(ref='J1',sym='Connector_Generic:Conn_01x02',fp='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',value='5V IN',lcsc='C124375',pins={'1':'+5V','2':'GND'},pos=(3,3),tht=True),
 dict(ref='J2',sym='Connector_Generic:Conn_01x06',fp='Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical',value='SWD',lcsc='C124380',pins={'1':'+3V3','2':'SWCLK','3':'GND','4':'SWDIO','5':'NRST','6':'SWO'},pos=(3,50),tht=True),
 dict(ref='J3',sym='Connector_Generic:Conn_01x03',fp='Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',value='UART GND TX RX',lcsc='C124376',pins={'1':'GND','2':'UART_TX','3':'UART_RX'},pos=(3,30),tht=True),
 dict(ref='Y1',sym='Device:Crystal_GND24',fp='Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm',value='8MHz',lcsc='C57131',pins={'1':'HSE_IN','3':'HSE_OUT','2':'GND','4':'GND'},pos=(8,40),rot=90),
 C('C3','20pF','C1648','HSE_IN','GND',(8,36.5),0), C('C4','20pF','C1648','HSE_OUT','GND',(8,43.5),0),
 R('R1','10k','C25804','BOOT0','GND',(30,58),0), C('C5','100nF','C14663','NRST','GND',(8,55),0),
 C('C6','2.2uF','C23630','VCAP1','GND',(49,55),0), C('C7','2.2uF','C23630','VCAP2','GND',(49,14),0),
 dict(ref='FB1',sym='Device:FerriteBead_Small',fp='Inductor_SMD:L_0603_1608Metric',value='BLM18PG221',lcsc='C80165',pins={'1':'+3V3','2':'VDDA'},pos=(8,20),rot=0),
 C('C8','1uF','C15849','VDDA','GND',(8,23),0), C('C9','100nF','C14663','VDDA','GND',(8,25),0),
 R('R2','1k','C21190','+3V3','LP_A',(50,60),0), dict(ref='D1',sym='Device:LED',fp='LED_SMD:LED_0603_1608Metric',value='PASS',lcsc='C2286',pins={'2':'LP_A','1':'LED_PASS'},pos=(54,60),rot=0),
 R('R3','1k','C21190','+3V3','LF_A',(50,63),0), dict(ref='D2',sym='Device:LED',fp='LED_SMD:LED_0603_1608Metric',value='FAIL red',lcsc='C2286',pins={'2':'LF_A','1':'LED_FAIL'},pos=(54,63),rot=0),
 dict(ref='#FLG01',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'+5V'}),dict(ref='#FLG02',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'GND'}),dict(ref='#FLG05',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'VDDA'}),
]
nv=sum(1 for v in mcu.values() if v=='+3V3'); nr=sum(1 for v in ram.values() if v=='+3V3')
k=10
import math
for i in range(nv):
    a=2*math.pi*i/nv; parts.append(C(f'C{k}','100nF','C14663','+3V3','GND',(30.05+17*math.cos(a),35.05+16*math.sin(a)),0)); k+=1
for i in range(nr):
    parts.append(C(f'C{k}','100nF','C14663','+3V3','GND',(62+i*2.2,22),90)); k+=1
notes=['STM32F429ZGT6 FMC SDRAM bank 1 (SDNE0/SDCKE0) -> IS42S16400J 64Mbit x16. SDCLK = HCLK/2 = 48 MHz (HCLK 96 MHz).',
 'Board INCOMPLETE: autorouted only partially; length matching NOT done. See DECISIONS.md']
gen.build('deliverables/07-matchgroup-test','SDRAM length-matched bus test vehicle',parts,86,70,layers=4,notes=notes,
 route_kw=dict(g=0.1,margin=0.03,fanout=('GND','+3V3')),zones=[('GND','In1'),('+3V3','In2')],track=0.15,clr=0.15,prolimits=(0.15,0.15),limit=60000,
 texts=[('SWD',3,46,0.8),('UART',3,27,0.8)])
