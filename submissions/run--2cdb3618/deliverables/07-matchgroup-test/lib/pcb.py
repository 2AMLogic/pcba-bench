import sys,math,pcbnew
from model import *
from pcbnew import VECTOR2I,FromMM,ToMM
B=pcbnew.BOARD()
B.SetCopperLayerCount(6)
names={}
def net(n):
    if n not in names:
        ni=pcbnew.NETINFO_ITEM(B,n); B.Add(ni); names[n]=ni
    return names[n]
def V(x,y): return VECTOR2I(FromMM(x),FromMM(y))
# placement of bottom caps
def padpos(ref,num):
    return pad_xy[(ref,num)]
fps={}
for r,p in parts.items():
    lib,name=p['fp'].split(':')
    fp=pcbnew.FootprintLoad(FP+lib+'.pretty',name)
    fp.SetReference(r); fp.SetValue(p['value'])
    fp.SetPosition(V(*p['pos']))
    if p['rot']: fp.SetOrientationDegrees(p['rot'])
    for pad in fp.Pads():
        n=p['conn'].get(pad.GetNumber())
        if n: pad.SetNet(net(n))
    fp.SetField('LCSC',p['lcsc']) if hasattr(fp,'SetField') else None
    B.Add(fp); fps[r]=fp
pad_xy={}
def padp(r,num):
    for pad in fps[r].Pads():
        if pad.GetNumber()==str(num): return (ToMM(pad.GetPosition().x),ToMM(pad.GetPosition().y))
# bottom caps: place inward of the associated pin
placed=[]
def place_cap(ref,pinref,pin,lat=0):
    px,py=padp(pinref,pin); c=fps[pinref].GetPosition(); cx,cy=ToMM(c.x),ToMM(c.y)
    dx,dy=cx-px,cy-py; d=math.hypot(dx,dy); ux,uy=dx/d,dy/d
    if pinref=='U2': ux,uy=(1 if px<cx else -1),0
    # candidates
    for dist in (3.2,4.4,5.6,6.8):
      for lat in (0,1.7,-1.7,3.4,-3.4):
        x=px+ux*dist-uy*lat; y=py+uy*dist+ux*lat
        if all(math.hypot(x-a,y-b)>2.0 for a,b in placed):
            placed.append((x,y)); return x,y
    raise Exception('noplace '+ref)
for ref,pinref,pin in dec+[('C5','U1',mp['VCAP_1']),('C6','U1',mp['VCAP_2'])]:
    x,y=place_cap(ref,pinref,pin)
    fp=fps[ref]; fp.SetPosition(V(x,y)); fp.Flip(V(x,y),False) 
    fp.SetOrientationDegrees(0)
    # orient: pads along radial axis
    if abs(x-px if False else 0)>9e9: pass
# board outline
W,H=100,70
for (a,b) in [((0,0),(W,0)),((W,0),(W,H)),((W,H),(0,H)),((0,H),(0,0))]:
    s=pcbnew.PCB_SHAPE(B); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(V(*a)); s.SetEnd(V(*b)); s.SetWidth(FromMM(0.1)); B.Add(s)
# mounting? none.
# plane vias: for each GND/+3V3 pad, via + stub
vias=[];stubs=[]
allpads=[]
for r,fp in fps.items():
    for pad in fp.Pads():
        bb=pad.GetBoundingBox(); 
        allpads.append((r,pad,ToMM(bb.GetLeft()),ToMM(bb.GetTop()),ToMM(bb.GetRight()),ToMM(bb.GetBottom()),pad.GetNetname(),pad.IsOnLayer(pcbnew.F_Cu) and not pad.IsOnLayer(pcbnew.B_Cu), pad.IsOnLayer(pcbnew.B_Cu) and not pad.IsOnLayer(pcbnew.F_Cu)))
def rect_dist(x,y,r):
    dx=max(r[0]-x,0,x-r[2]);dy=max(r[1]-y,0,y-r[3]);return math.hypot(dx,dy)
def seg_pt(ax,ay,bx,by,x,y):
    dx,dy=bx-ax,by-ay;t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)));return math.hypot(ax+t*dx-x,ay+t*dy-y)
VR=0.3;CLR=0.16
def free(x,y,netn,side,ax,ay):
    if not(1<x<W-1 and 1<y<H-1): return False
    for (r,pad,l,t,rr,b,nn,top,bot) in allpads:
        if nn==netn: continue
        # pad on same side as stub or thru-hole
        if rect_dist(x,y,(l,t,rr,b))<VR+CLR+0.05: return False
        # stub segment close to other pad (same side)
        if (top and side=='F') or (bot and side=='B') or (not top and not bot):
            for k in range(1,11):
                sx=ax+(x-ax)*k/10;sy=ay+(y-ay)*k/10
                if rect_dist(sx,sy,(l,t,rr,b))<0.125+0.15: return False
    for (vx,vy,vn) in vias:
        if vn!=netn and math.hypot(x-vx,y-vy)<0.6+CLR+0.05: return False
        if vn==netn and math.hypot(x-vx,y-vy)<0.9: return False
    return True
tgt=[]
for (r,pad,l,t,rr,b,nn,top,bot) in allpads:
    if nn in('GND','+3V3') and r!='J1' or (r=='J1' and nn in ('GND',)) or (r=='J1' and False):
        tgt.append((r,pad,nn,top,bot))
# through-hole pads (J*) only via if needed -> they connect to plane via own barrel; skip
def addvia(x,y,n):
    v=pcbnew.PCB_VIA(B); v.SetPosition(V(x,y)); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3)); v.SetNet(net(n)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLocked(True); B.Add(v)
def addtrk(a,b,n,layer,w=0.3):
    t=pcbnew.PCB_TRACK(B); t.SetStart(V(*a)); t.SetEnd(V(*b)); t.SetWidth(FromMM(w)); t.SetLayer(layer); t.SetNet(net(n)); t.SetLocked(True); B.Add(t)
fail=[]
for (r,pad,nn,top,bot) in tgt:
    if not top and not bot: continue
    ax,ay=ToMM(pad.GetPosition().x),ToMM(pad.GetPosition().y)
    c=fps[r].GetPosition(); cx,cy=ToMM(c.x),ToMM(c.y)
    side='F' if top else 'B'
    # inward direction candidates first
    base=math.atan2(cy-ay,cx-ax)
    ok=False
    for dist in (1.0,1.3,1.5,1.8,2.2,2.8,3.4,4.0):
        for da in (0,20,-20,40,-40,60,-60,80,-80,100,-100,120,-120,160,-160,180):
            ang=base+math.radians(da)
            x=ax+dist*math.cos(ang);y=ay+dist*math.sin(ang)
            if free(x,y,nn,side,ax,ay):
                vias.append((x,y,nn)); addvia(x,y,nn)
                addtrk((ax,ay),(x,y),nn,pcbnew.F_Cu if side=='F' else pcbnew.B_Cu,0.25)
                ok=True;break
        if ok:break
    if not ok: fail.append((r,pad.GetNumber()))
print('plane via fails',fail)
# zones
def zone(layer,n):
    z=pcbnew.ZONE(B); z.SetLayer(layer); z.SetNet(net(n))
    ch=pcbnew.SHAPE_LINE_CHAIN()
    for p in [(0.3,0.3),(W-0.3,0.3),(W-0.3,H-0.3),(0.3,H-0.3)]: ch.Append(FromMM(p[0]),FromMM(p[1]))
    ch.SetClosed(True); z.Outline().AddOutline(ch)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL if False else pcbnew.ZONE_CONNECTION_FULL)
    z.SetMinThickness(FromMM(0.2)); B.Add(z)
zone(pcbnew.In1_Cu,'GND'); zone(pcbnew.In4_Cu,'+3V3')
B.SetLayerName(pcbnew.In1_Cu,'In1.Cu') 
pcbnew.SaveBoard(sys.argv[1],B)
print('saved',len(vias),'vias')
