import re,sys
s=open(sys.argv[1]).read()
m=re.search(r'    \(class kicad_default.*?\n    \)\n',s,re.S)
nets=re.findall(r'\(net (\S+)\n\s+\(pins',s)
data=[n for n in nets if re.match(r'SDRAM_(DQ\d+|DQM[LH])$',n)]
addr=[n for n in nets if re.match(r'SDRAM_(A\d+|BA\d)$',n)]
ctrl=[n for n in nets if n in('SDRAM_CKE','SDRAM_CS_N','SDRAM_WE_N','SDRAM_CAS_N','SDRAM_RAS_N')]
clk=['SDRAM_CLK']
rest=[n for n in nets if n not in data+addr+ctrl+clk]
V='(use_via "Via[0-5]_600:300_um")'
def cls(name,ns,layers,w,extra=''):
    ul='(use_layer %s)'%' '.join(layers) if layers else ''
    return '    (class %s %s\n      (circuit %s %s)\n      (rule (width %d) (clearance 150) %s)\n    )\n'%(name,' '.join(ns),ul,V,w,extra)
new=cls('kicad_default',rest,None,200)+cls('DATA',data,['F.Cu','In2.Cu'],160)+cls('ADDR',addr+ctrl,['F.Cu','In3.Cu','B.Cu'],160)+cls('CLK',clk,['F.Cu','In3.Cu','B.Cu'],160,'(clearance 450 (type wire_wire))')
s=s.replace(m.group(0),new)
s=s.replace('(clearance 200)\n      (clearance 50 (type smd_smd))','(clearance 150)\n      (clearance 50 (type smd_smd))')
open(sys.argv[2],'w').write(s)
