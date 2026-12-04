import sys; sys.path.insert(0,'tools'); import gen, pcbnew
W_, S_ = 0.20, 0.20   # diff pair width / gap (mm)
XD, XR = 15.0, 37.0
YC = [7, 16, 25, 34]
parts=[]
for k in range(4):
    ch=k+1; y=YC[k]
    parts += [
     dict(ref=f'U{2*k+1}',sym='Interface:SN65LVDS1DBV',fp='Package_TO_SOT_SMD:SOT-23-5',value='SN65LVDS1DBVR',lcsc='C465731',
          pins={'1':'+3V3','2':'GND','3':f'CH{ch}_N','4':f'CH{ch}_P','5':f'IN{ch}'},pos=(XD,y),rot=90),
     dict(ref=f'U{2*k+2}',sym='Interface:SN65LVDS2DBV',fp='Package_TO_SOT_SMD:SOT-23-5',value='SN65LVDS2DBVR',lcsc='C38204',
          pins={'1':'+3V3','2':'GND','3':f'CH{ch}_P','4':f'CH{ch}_N','5':f'OUT{ch}'},pos=(XR,y),rot=270),
     dict(ref=f'R{2*k+1}',sym='Device:R',fp='Resistor_SMD:R_0805_2012Metric',value='100R 1%',lcsc='C17408',pins={'1':f'CH{ch}_P','2':f'CH{ch}_N'},pos=(XR-3.2,y),rot=270),
     dict(ref=f'R{2*k+2}',sym='Device:R',fp='Resistor_SMD:R_0603_1608Metric',value='10k',lcsc='C25804',pins={'1':f'IN{ch}','2':'GND'},pos=(XD-5,y-2.5),rot=0),
     dict(ref=f'C{2*k+1}',sym='Device:C',fp='Capacitor_SMD:C_0603_1608Metric',value='100nF',lcsc='C14663',pins={'1':'+3V3','2':'GND'},pos=(XD-1,y+3.2),rot=0),
     dict(ref=f'C{2*k+2}',sym='Device:C',fp='Capacitor_SMD:C_0603_1608Metric',value='100nF',lcsc='C14663',pins={'1':'+3V3','2':'GND'},pos=(XR+1,y+3.2),rot=0),
    ]
H24='Connector_PinHeader_2.54mm:PinHeader_2x04_P2.54mm_Vertical'
parts += [
 dict(ref='J1',sym='Connector_Generic:Conn_02x04_Odd_Even',fp=H24,value='LVTTL IN',lcsc='C53055679',pins={'1':'IN1','2':'GND','3':'IN2','4':'GND','5':'IN3','6':'GND','7':'IN4','8':'GND'},pos=(3,16.2),tht=True),
 dict(ref='J2',sym='Connector_Generic:Conn_02x04_Odd_Even',fp=H24,value='LVTTL OUT',lcsc='C53055679',pins={'1':'OUT1','2':'GND','3':'OUT2','4':'GND','5':'OUT3','6':'GND','7':'OUT4','8':'GND'},pos=(44,16.2),tht=True),
 dict(ref='J3',sym='Connector_Generic:Conn_01x02',fp='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',value='3V3 IN',lcsc='C124375',pins={'1':'+3V3','2':'GND'},pos=(4,39),rot=90,tht=True),
 dict(ref='C9',sym='Device:C',fp='Capacitor_SMD:C_1206_3216Metric',value='22uF',lcsc='C12891',pins={'1':'+3V3','2':'GND'},pos=(11,40.5),rot=0),
 dict(ref='#FLG01',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'+3V3'}),
 dict(ref='#FLG02',sym='power:PWR_FLAG',fp='',value='PWR_FLAG',pins={'1':'GND'}),
]
def padpos(B, ref, num):
    fp=B.fps[ref]
    for p in fp.Pads():
        if p.GetNumber()==num: return (pcbnew.ToMM(p.GetPosition().x)-B.ox, pcbnew.ToMM(p.GetPosition().y)-B.oy)
LEN={}
def pre(B):
    h=(W_+S_)/2
    for k in range(4):
        ch=k+1
        P0=padpos(B,f'U{2*k+1}','4'); N0=padpos(B,f'U{2*k+1}','3')
        P1=padpos(B,f'U{2*k+2}','3'); N1=padpos(B,f'U{2*k+2}','4')
        print(ch,P0,N0,P1,N1)
        yc=(P0[1]+N0[1])/2
        for net,a,b in ((f'CH{ch}_P',P0,P1),(f'CH{ch}_N',N0,N1)):
            sgn = 1 if a[1]>yc else -1
            dy=abs(a[1]-yc)-h
            xa=a[0]+0.5; xb=b[0]-2.6-0.6
            pts=[a,(xa,a[1]),(xa+dy,yc+sgn*h),(xb-dy,yc+sgn*h),(xb,b[1]),b]
            L=0
            for p,q in zip(pts,pts[1:]):
                B.seg(net,pcbnew.F_Cu,p,q,W_); L+=((q[0]-p[0])**2+(q[1]-p[1])**2)**.5
            LEN[net]=L
    print(LEN)
notes=['4x LVTTL->LVDS->LVTTL channels. SN65LVDS1 driver, 100R 0805 termination at receiver, SN65LVDS2 receiver.',
       'Stackup JLC04161H-7628: L1 signal / L2 GND plane / L3 +3V3 plane / L4 GND pour. Pairs on L1, W=0.20 S=0.20 mm.']
B,f=gen.build('deliverables/06-diffpair-test','Four-channel LVDS link test coupon',parts,49,44,layers=4,notes=notes,pre=pre,
 route_kw=dict(fanout=('GND','+3V3')),zones=[('GND','In1'),('+3V3','In2'),('GND','B'),('GND','F')],
 texts=[('IN',3,11.5,1),('OUT',45.3,11.5,1),('+3V3',3,36.3,0.8),('GND',6.5,36.3,0.8),('S',1,15.5,0.7),('G',6.5,24.5,0.7)],track=0.25,clr=0.2)
open('deliverables/06-diffpair-test/pair_lengths.txt','w').write('\n'.join(f'{k}: {v:.4f} mm' for k,v in LEN.items()))
