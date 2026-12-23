from sx import *
S='/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/'
FP='/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/'
def symfile(l): return S+l+'.kicad_sym'
parts={}   # ref -> dict(lib,sym,fp,fppath,value,lcsc,conn{pin:net},pos,rot,side)
def add(ref,lib,sym,fp,value,lcsc,pos,rot=0,side='F',conn=None,nc=None):
    parts[ref]=dict(ref=ref,lib=lib,sym=sym,fp=fp,value=value,lcsc=lcsc,pos=pos,rot=rot,side=side,conn=conn or {})
# --- MCU
mcusym=find_sym(symfile('MCU_ST_STM32F4'),'STM32F429Z_E-G_Tx')
mp={n:num for num,n,*_ in pins(mcusym)}   # name->number (unique for ports)
mpins=pins(mcusym)
mconn={}
def mset(name,net): mconn[mp[name]]=net
FMC={'A0':'PF0','A1':'PF1','A2':'PF2','A3':'PF3','A4':'PF4','A5':'PF5','A6':'PF12','A7':'PF13','A8':'PF14','A9':'PF15','A10':'PG0','A11':'PG1',
'BA0':'PG4','BA1':'PG5','DQ0':'PD14','DQ1':'PD15','DQ2':'PD0','DQ3':'PD1','DQ4':'PE7','DQ5':'PE8','DQ6':'PE9','DQ7':'PE10','DQ8':'PE11','DQ9':'PE12','DQ10':'PE13','DQ11':'PE14','DQ12':'PE15','DQ13':'PD8','DQ14':'PD9','DQ15':'PD10',
'DQML':'PE0','DQMH':'PE1','CLK':'PG8','WE_N':'PC0','CS_N':'PC2','CKE':'PC3','CAS_N':'PG15','RAS_N':'PF11'}
for s,p in FMC.items(): mset(p,'SDRAM_'+s)
for pn,num in mp.items():
    pass
vdd=[n for n,nm,*_ in mpins if nm=='VDD']
vss=[n for n,nm,*_ in mpins if nm=='VSS']
for n in vdd: mconn[n]='+3V3'
for n in vss: mconn[n]='GND'
mconn[mp['VSSA']]='GND'; mconn[mp['VDDA']]='VDDA'; mconn[mp['VREF+']]='VDDA'; mconn[mp['VBAT']]='+3V3'
mconn[mp['PDR_ON']]='+3V3'
mconn[mp['VCAP_1']]='VCAP1'; mconn[mp['VCAP_2']]='VCAP2'
mconn[mp['NRST']]='NRST'; mconn[mp['BOOT0']]='BOOT0'
mconn[mp['PA13']]='SWDIO'; mconn[mp['PA14']]='SWCLK'
mconn[mp['PA9']]='UART_TX'; mconn[mp['PA10']]='UART_RX'
mconn[mp['PG13']]='LED_PASS_K'; mconn[mp['PG14']]='LED_FAIL_K'
add('U1','MCU_ST_STM32F4','STM32F429Z_E-G_Tx','Package_QFP:LQFP-144_20x20mm_P0.5mm','STM32F429ZGT6','C46525',(32,35),conn=mconn)
# --- SDRAM
sd=find_sym(symfile('Memory_RAM'),'AS4C4M16SA'); sdp=pins(sd)
sconn={}
for num,nm,*_ in sdp:
    if nm in('VDD','VDDQ'): sconn[num]='+3V3'
    elif nm in('VSS','VSSQ'): sconn[num]='GND'
    elif nm.startswith('DQ') and nm[2:].isdigit(): sconn[num]='SDRAM_'+nm
    elif nm=='LDQM': sconn[num]='SDRAM_DQML'
    elif nm=='UDQM': sconn[num]='SDRAM_DQMH'
    elif nm=='A10/AP': sconn[num]='SDRAM_A10'
    elif nm in('A%d'%i for i in range(12)) or nm in('BA0','BA1','CKE'): sconn[num]='SDRAM_'+nm
    elif nm=='CLK': sconn[num]='SDRAM_CLK'
    elif nm=='~{WE}': sconn[num]='SDRAM_WE_N'
    elif nm=='~{CAS}': sconn[num]='SDRAM_CAS_N'
    elif nm=='~{RAS}': sconn[num]='SDRAM_RAS_N'
    elif nm=='~{CS}': sconn[num]='SDRAM_CS_N'
add('U2','Memory_RAM','AS4C4M16SA','Package_SO:TSOP-II-54_22.2x10.16mm_P0.8mm','AS4C4M16SA-6TIN','C1523882',(74,35),conn=sconn)
# --- regulator, connectors
add('U3','Regulator_Linear','AP1117-15','Package_TO_SOT_SMD:SOT-223-3_TabPin2','AMS1117-3.3','C6186',(18,62),conn={'1':'GND','2':'+3V3','3':'+5V'})
add('J1','Connector_Generic','Conn_01x02','Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical','5V_IN','C124378',(6,60),conn={'1':'+5V','2':'GND'})
add('J2','Connector_Generic','Conn_01x05','Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical','SWD','C124374',(20,6),rot=90,conn={'1':'+3V3','2':'SWDIO','3':'SWCLK','4':'NRST','5':'GND'})
add('J3','Connector_Generic','Conn_01x03','Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical','UART','C124375',(45,6),rot=90,conn={'1':'GND','2':'UART_TX','3':'UART_RX'})
# LEDs
add('D1','Device','LED','LED_SMD:LED_0603_1608Metric','RED FAIL','C2286',(80,64),conn={'1':'LED_FAIL_K','2':'LED_FAIL_A'})
add('D2','Device','LED','LED_SMD:LED_0603_1608Metric','GREEN PASS','C72043',(86,64),conn={'1':'LED_PASS_K','2':'LED_PASS_A'})
add('R1','Device','R','Resistor_SMD:R_0603_1608Metric','1k','C21190',(80,60),rot=90,conn={'1':'+3V3','2':'LED_FAIL_A'})
add('R2','Device','R','Resistor_SMD:R_0603_1608Metric','1k','C21190',(86,60),rot=90,conn={'1':'+3V3','2':'LED_PASS_A'})
add('R3','Device','R','Resistor_SMD:R_0603_1608Metric','10k','C25804',(8,14),rot=90,conn={'1':'BOOT0','2':'GND'})
add('R4','Device','R','Resistor_SMD:R_0603_1608Metric','10k','C25804',(8,24),rot=90,conn={'1':'+3V3','2':'NRST'})
add('R5','Device','R','Resistor_SMD:R_0603_1608Metric','10R','C22859',(8,34),rot=90,conn={'1':'+3V3','2':'VDDA'})
add('C1','Device','C','Capacitor_SMD:C_0603_1608Metric','100nF','C14663',(12,24),rot=90,conn={'1':'NRST','2':'GND'})
add('C2','Device','C','Capacitor_SMD:C_0805_2012Metric','10uF','C15850',(10,66),rot=90,conn={'1':'+5V','2':'GND'})
add('C3','Device','C','Capacitor_SMD:C_0805_2012Metric','22uF','C45783',(26,62),rot=90,conn={'1':'+3V3','2':'GND'})
add('C4','Device','C','Capacitor_SMD:C_0805_2012Metric','10uF','C15850',(30,62),rot=90,conn={'1':'+3V3','2':'GND'})
add('C5','Device','C','Capacitor_SMD:C_0603_1608Metric','2.2uF','C23630',(0,0),side='B',conn={'1':'VCAP1','2':'GND'})
add('C6','Device','C','Capacitor_SMD:C_0603_1608Metric','2.2uF','C23630',(0,0),side='B',conn={'1':'VCAP2','2':'GND'})
add('C7','Device','C','Capacitor_SMD:C_0805_2012Metric','4.7uF','C1779',(12,34),rot=90,conn={'1':'VDDA','2':'GND'})
# per-pin decoupling (100nF) on bottom side, placed later near pins
dec=[]  # (ref, pinref, pinnum, net)
k=10
def decap(pinref,pin,net):
    global k
    r='C%d'%k;k+=1
    add(r,'Device','C','Capacitor_SMD:C_0603_1608Metric','100nF','C14663',(0,0),side='B',conn={'1':net,'2':'GND'})
    dec.append((r,pinref,pin))
for n in vdd: decap('U1',n,'+3V3')
decap('U1',mp['VDDA'],'VDDA'); decap('U1',mp['VREF+'],'VDDA'); decap('U1',mp['VBAT'],'+3V3')
for num,nm,*_ in sdp:
    if nm in('VDD','VDDQ'): decap('U2',num,'+3V3')
