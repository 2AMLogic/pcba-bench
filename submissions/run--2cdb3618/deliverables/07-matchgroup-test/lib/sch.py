import uuid,sys
from model import *
def U(): return str(uuid.uuid4())
def ser(x,ind=0):
    if isinstance(x,list):
        return '('+' '.join(ser(y) for y in x)+')'
    return x
libcache={}
def getsym(lib,name):
    k=(lib,name)
    if k not in libcache:
        s=find_sym(symfile(lib),name)
        s=list(s); s[1]='"%s:%s"'%(lib,name)
        libcache[k]=s
    return libcache[k]
ROOT=U()
out=[]
syms=[]
need=set()
for p in parts.values(): need.add((p['lib'],p['sym']))
need|={('power','GND'),('power','+3V3'),('power','+5V'),('power','PWR_FLAG')}
libs=''.join(ser(getsym(l,s))+'\n' for l,s in sorted(need))
body=[]
def eff(sz=1.27,extra=''): return '(effects (font (size %s %s))%s)'%(sz,sz,extra)
def prop(n,v,x,y,hide=False):
    return '(property "%s" "%s" (at %s %s 0) %s)'%(n,v,x,y,eff(1.27,' (hide yes)' if hide else ''))
def inst(lib,sym,ref,val,fp,x,y,rot=0,extra='',pinnums=()):
    pins_=''.join('(pin "%s" (uuid "%s"))'%(n,U()) for n in pinnums)
    return ('(symbol (lib_id "%s:%s") (at %s %s %s) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "%s") %s %s %s %s %s %s (instances (project "board" (path "/%s" (reference "%s") (unit 1)))))\n'
      %(lib,sym,x,y,rot,U(),prop('Reference',ref,x,y-3),prop('Value',val,x,y+3),prop('Footprint',fp,x,y,True),prop('Datasheet','~',x,y,True),extra,'',ROOT,ref)).replace('  ',' ')
# placement of symbols on A1 sheet
pos={'U1':(150,160),'U2':(290,160),'U3':(60,60),'J1':(30,60),'J2':(60,110),'J3':(90,110),'D1':(300,40),'D2':(330,40),
'R1':(300,20),'R2':(330,20),'R3':(40,140),'R4':(40,170),'R5':(40,200),'C1':(70,170),'C2':(30,90),'C3':(90,60),'C4':(110,60),'C5':(70,200),'C6':(90,200),'C7':(70,230)}
n=0
for r,p in parts.items():
    if r not in pos:
        pos[r]=(40+(n%12)*18,260+(n//12)*14);n+=1
pwr={'GND':'GND','+3V3':'+3V3','+5V':'+5V'}
usedpins={}
for r,p in parts.items():
    sym=getsym(p['lib'],p['sym'])
    pl={x[0]:x for x in pins(sym)}
    X,Y=pos[r]
    X=round(X/2.54)*2.54;Y=round(Y/2.54)*2.54
    p['sch']=(X,Y)
    allp=pins(sym)
    nums=[a[0] for a in allp]
    # unique pin numbers
    nums=list(dict.fromkeys(nums))
    body.append(inst(p['lib'],p['sym'],r,p['value'],p['fp'],X,Y,0,prop('LCSC',p['lcsc'],X,Y,True),nums))
    for num,nm,px,py,ang,_ in allp:
        net=p['conn'].get(num)
        x=round(X+px,2);y=round(Y-py,2)
        if net is None:
            body.append('(no_connect (at %s %s) (uuid "%s"))\n'%(x,y,U()))
        elif net in pwr:
            ps=getsym('power',pwr[net]); 
            body.append(inst('power',pwr[net],'#PWR%d'%len(body),net,'',x,y,0,'',['1']))
        else:
            body.append('(global_label "%s" (shape passive) (at %s %s 0) (effects (font (size 1.27 1.27)) (justify left)) (uuid "%s") (property "Intersheetrefs" "${INTERSHEET_REFS}" (at %s %s 0) (effects (font (size 1.27 1.27)) (hide yes))))\n'%(net,x,y,U(),x,y))
# PWR_FLAGs on J1 pins
J=parts['J1'];X,Y=J['sch']
jp=pins(getsym('Connector_Generic','Conn_01x02'))
for num,nm,px,py,ang,_ in jp:
    # flag placed at the pin end together with the power symbol
    body.append(inst('power','PWR_FLAG','#FLG%s'%num,'PWR_FLAG','',round(X+px,2),round(Y-py,2),0,'',['1']))
for num,nm,px,py,ang,_ in pins(getsym('MCU_ST_STM32F4','STM32F429Z_E-G_Tx')):
    if nm=='VDDA':
        X,Y=parts['U1']['sch']
        body.append(inst('power','PWR_FLAG','#FLGA','PWR_FLAG','',round(X+px,2),round(Y-py,2),0,'',['1']))
hdr='(kicad_sch (version 20260101) (generator "eeschema") (generator_version "10.0") (uuid "%s") (paper "A1")\n(lib_symbols\n%s)\n'%(ROOT,libs)
open(sys.argv[1],'w').write(hdr+''.join(body)+'(sheet_instances (path "/" (page "1")))\n(embedded_fonts no)\n)\n')
