import pcbnew,sys,math,collections
from pcbnew import ToMM
b=pcbnew.LoadBoard(sys.argv[1])
L=collections.defaultdict(float);V=collections.defaultdict(int);lay=collections.defaultdict(set)
for t in b.GetTracks():
    n=t.GetNetname()
    if t.GetClass()=='PCB_VIA': V[n]+=1
    else:
        L[n]+=ToMM(t.GetLength()); lay[n].add(t.GetLayerName())
# via length: board thickness ~1.6 per full via; approximate per via traversal layer span
grp={'G1':['SDRAM_DQ%d'%i for i in range(8)]+['SDRAM_DQML'],'G2':['SDRAM_DQ%d'%i for i in range(8,16)]+['SDRAM_DQMH'],
'G3':['SDRAM_A%d'%i for i in range(12)]+['SDRAM_BA0','SDRAM_BA1'],'G4':['SDRAM_CKE','SDRAM_CS_N','SDRAM_WE_N','SDRAM_CAS_N','SDRAM_RAS_N','SDRAM_CLK']}
for g,ns in grp.items():
    ls=[L[n] for n in ns]
    print(g,'min %.1f max %.1f spread %.1f'%(min(ls),max(ls),max(ls)-min(ls)))
    for n in ns: print('  %-12s %6.1f vias %d %s'%(n,L[n],V[n],sorted(lay[n])))
print('clk',L['SDRAM_CLK'])
