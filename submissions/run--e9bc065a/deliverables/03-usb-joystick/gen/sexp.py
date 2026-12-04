import re

def parse(text):
    tokens = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', text)
    pos = 0
    def rd():
        nonlocal pos
        t = tokens[pos]; pos += 1
        if t == '(':
            l = []
            while tokens[pos] != ')':
                l.append(rd())
            pos += 1
            return l
        return t
    out = []
    while pos < len(tokens):
        out.append(rd())
    return out

def dump(x, ind=0):
    if isinstance(x, list):
        if all(not isinstance(e, list) for e in x):
            return '(' + ' '.join(x) + ')'
        s = '(' + ' '.join(e for e in x if not isinstance(e, list) ) if False else None
        parts = []
        for e in x:
            parts.append(dump(e, ind + 1))
        res = '(' + parts[0]
        for p, e in zip(parts[1:], x[1:]):
            if isinstance(e, list):
                res += '\n' + '\t' * (ind + 1) + p
            else:
                res += ' ' + p
        return res + ')'
    return x

def find(l, key):
    return [e for e in l if isinstance(e, list) and e and e[0] == key]
