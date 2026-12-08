import pcbnew,sys,re,collections
from pcbnew import ToMM
b=pcbnew.LoadBoard(sys.argv[1])
print(pcbnew.ImportSpecctraSES(b,sys.argv[2]))
pcbnew.SaveBoard(sys.argv[3],b)
