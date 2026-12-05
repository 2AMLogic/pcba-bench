import pcbnew, subprocess, json
P='/tmp/w09/board.kicad_pcb'
def drc():
    subprocess.run(['kicad-cli','pcb','drc','--severity-error','--format','json','-o','/tmp/w09/d.json',P],capture_output=True)
    d=json.load(open('/tmp/w09/d.json')); return len(d['violations'])+len(d['unconnected_items'])
b=pcbnew.LoadBoard(P)
segs=[t for t in b.GetTracks() if t.GetClass()=='PCB_TRACK' and t.GetNetname() in ('PHASE_A','PHASE_B','PHASE_C','ISENSE','VIN_RAW','VIN_F') and pcbnew.ToMM(t.GetWidth())<0.25]
print('narrow segs',len(segs))
ids=[(t.m_Uuid.AsString()) for t in segs]
for w in (0.5,0.35,0.3):
    for uid in ids:
        b=pcbnew.LoadBoard(P)
        t=[x for x in b.GetTracks() if x.m_Uuid.AsString()==uid][0]
        if pcbnew.ToMM(t.GetWidth())>=w: continue
        old=t.GetWidth(); t.SetWidth(pcbnew.FromMM(w))
        pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(P,b)
        if drc()!=5:
            b=pcbnew.LoadBoard(P); t=[x for x in b.GetTracks() if x.m_Uuid.AsString()==uid][0]; t.SetWidth(old)
            pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(P,b)
b=pcbnew.LoadBoard(P)
print('remaining narrow',sum(1 for t in b.GetTracks() if t.GetClass()=='PCB_TRACK' and t.GetNetname() in ('PHASE_A','PHASE_B','PHASE_C','ISENSE','VIN_RAW','VIN_F') and pcbnew.ToMM(t.GetWidth())<0.25), 'final drc', drc())
