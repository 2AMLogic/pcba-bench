import re
def parse(s):
    tok=re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()]+',s)
    i=0
    def rd():
        nonlocal i
        t=tok[i];i+=1
        if t=='(':
            l=[]
            while tok[i]!=')': l.append(rd())
            i+=1
            return l
        return t
    return rd()
def unq(t): return t[1:-1] if isinstance(t,str) and t.startswith('"') else t
def find_sym(path,name):
    d=parse(open(path).read())
    for x in d[1:]:
        if isinstance(x,list) and x[0]=='symbol' and unq(x[1])==name: return x
def pins(sym):
    out=[]
    def walk(x):
        if isinstance(x,list):
            if x and x[0]=='pin':
                at=[y for y in x if isinstance(y,list) and y[0]=='at'][0]
                nm=[y for y in x if isinstance(y,list) and y[0]=='name'][0]
                nu=[y for y in x if isinstance(y,list) and y[0]=='number'][0]
                out.append((unq(nu[1]),unq(nm[1]),float(at[1]),float(at[2]),float(at[3]),x[1]))
            for y in x: walk(y)
    walk(sym);return out
