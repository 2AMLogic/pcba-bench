import sys, os, uuid, math, heapq, json, subprocess, csv
sys.path.insert(0, os.path.dirname(__file__))
import sexp
import pcbnew

KI = '/Applications/KiCad/KiCad.app/Contents/SharedSupport'
SYMDIR = KI + '/symbols'
FPDIR = KI + '/footprints'
U = lambda: str(uuid.uuid4())
_libcache = {}
EXTRA_LIBS = {}

def make_symbol_lib(path, name, left, right, ref='U', fp=''):
    h = max(len(left), len(right)) * 2.54 + 2.54
    L = []
    for i, (num, nm, typ) in enumerate(left):
        L.append(f'(pin {typ} line (at -12.7 {h/2 - 2.54 - i*2.54:.2f} 0) (length 2.54) (name "{nm}" (effects (font (size 1.27 1.27)))) (number "{num}" (effects (font (size 1.27 1.27)))))')
    for i, (num, nm, typ) in enumerate(right):
        L.append(f'(pin {typ} line (at 12.7 {h/2 - 2.54 - i*2.54:.2f} 180) (length 2.54) (name "{nm}" (effects (font (size 1.27 1.27)))) (number "{num}" (effects (font (size 1.27 1.27)))))')
    txt = f'''(kicad_symbol_lib (version 20241209) (generator "gen")
(symbol "{name}" (in_bom yes) (on_board yes)
(property "Reference" "{ref}" (at 0 {h/2+1.27:.2f} 0) (effects (font (size 1.27 1.27))))
(property "Value" "{name}" (at 0 {-h/2-1.27:.2f} 0) (effects (font (size 1.27 1.27))))
(property "Footprint" "{fp}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
(symbol "{name}_0_1" (rectangle (start -10.16 {h/2:.2f}) (end 10.16 {-h/2:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))
(symbol "{name}_1_1"
''' + '\n'.join(L) + '))\n)\n'
    open(path, 'w').write(txt)



def lib_symbol(libid):
    lib, name = libid.split(':')
    if lib not in _libcache:
        path = EXTRA_LIBS.get(lib, f'{SYMDIR}/{lib}.kicad_sym')
        _libcache[lib] = sexp.parse(open(path).read())[0]
    L = _libcache[lib]
    syms = {s[1].strip('"'): s for s in sexp.find(L, 'symbol')}
    s = syms[name]
    ext = sexp.find(s, 'extends')
    if ext:
        parent = syms[ext[0][1].strip('"')]
        pname = parent[1].strip('"')
        props = sexp.find(s, 'property')
        pkeys = {p[1] for p in props}
        new = ['symbol', f'"{libid}"']
        for e in parent[2:]:
            if isinstance(e, list) and e[0] == 'property' and e[1] in pkeys:
                continue
            if isinstance(e, list) and e[0] == 'symbol':
                e = [e[0], e[1].replace(pname, name)] + e[2:]
            new.append(e)
        for p in props:
            new.append(p)
        return new
    return ['symbol', f'"{libid}"'] + s[2:]


def sym_pins(symdef):
    pins = {}
    def walk(l, unit):
        for e in l:
            if isinstance(e, list):
                if e[0] == 'symbol':
                    nm = e[1].strip('"'); parts = nm.split('_')
                    u = int(parts[-2]) if len(parts) >= 3 and parts[-2].isdigit() else 0
                    walk(e, u)
                elif e[0] == 'pin':
                    at = sexp.find(e, 'at')[0]
                    num = sexp.find(e, 'number')[0][1].strip('"')
                    if unit in (0, 1):
                        pins[num] = (float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0)
    walk(symdef[2:], 0)
    return pins


def q(s):
    return '"' + str(s).replace('"', '\\"') + '"'


def prop(k, v, x, y, hide=False):
    h = ' (hide yes)' if hide else ''
    return f'(property {q(k)} {q(v)} (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)){h}))'


def write_schematic(path, parts, title, notes=()):
    root = U()
    libsyms = {}
    body = []
    flags = []
    # layout grid
    x0, y0 = 30.48, 30.48
    col = 0; row_y = y0; maxh = 0; cx = x0
    for p in parts:
        if p['sym'] not in libsyms:
            libsyms[p['sym']] = lib_symbol(p['sym'])
        sd = libsyms[p['sym']]
        pins = sym_pins(sd)
        xs = [v[0] for v in pins.values()] or [0]; ys = [v[1] for v in pins.values()] or [0]
        w = max(xs) - min(xs) + 25; h = max(ys) - min(ys) + 15
        if cx + w > 380:
            cx = x0; row_y += maxh; maxh = 0
        X = round((cx - min(xs) + 8) / 2.54) * 2.54
        Y = round((row_y + max(ys) + 5) / 2.54) * 2.54
        cx += w; maxh = max(maxh, h)
        p['_sch'] = (X, Y)
        ref = p['ref']
        hidden_ref = ref.startswith('#')
        s = [f'(symbol (lib_id {q(p["sym"])}) (at {X:.2f} {Y:.2f} 0) (unit 1) (exclude_from_sim no) (in_bom {"no" if hidden_ref else "yes"}) (on_board {"no" if hidden_ref else "yes"}) (dnp no) (uuid {U()})',
             prop('Reference', ref, X, Y - max(ys) - 3, hidden_ref),
             prop('Value', p.get('value', ''), X, Y - min(ys) + 3),
             prop('Footprint', p.get('fp', ''), X, Y, True),
             prop('Datasheet', p.get('datasheet', '~'), X, Y, True)]
        if p.get('lcsc'):
            s.append(prop('LCSC', p['lcsc'], X, Y, True))
        if p.get('mpn'):
            s.append(prop('MPN', p['mpn'], X, Y, True))
        for n in pins:
            s.append(f'(pin {q(n)} (uuid {U()}))')
        s.append(f'(instances (project "board" (path "/{root}" (reference {q(ref)}) (unit 1))))')
        s.append(')')
        body.append('\n'.join(s))
        for n, (px, py, pa) in pins.items():
            ax, ay = X + px, Y - py
            net = p['pins'].get(n)
            if net is None:
                body.append(f'(no_connect (at {ax:.2f} {ay:.2f}) (uuid {U()}))')
            else:
                ang = {0: 180, 180: 0, 90: 270, 270: 90}.get(int(pa), 0)
                just = 'right' if ang == 180 else 'left'
                body.append(f'(label {q(net)} (at {ax:.2f} {ay:.2f} {ang}) (effects (font (size 1.0 1.0)) (justify {just} bottom)) (uuid {U()}))')
    ty = row_y + maxh + 10
    for i, t in enumerate(notes):
        body.append(f'(text {q(t)} (exclude_from_sim no) (at 30 {ty + i*5:.2f} 0) (effects (font (size 1.5 1.5)) (justify left bottom)) (uuid {U()}))')
    ls = '\n'.join(sexp.dump(v, 1) for v in libsyms.values())
    out = f'''(kicad_sch (version 20250114) (generator "eeschema") (generator_version "10.0") (uuid {root}) (paper "A3")
(title_block (title {q(title)}))
(lib_symbols
{ls}
)
{chr(10).join(body)}
(sheet_instances (path "/" (page "1")))
(embedded_fonts no)
)
'''
    open(path, 'w').write(out)


# ---------------------------------------------------------------- PCB
MM = pcbnew.FromMM


def load_fp(fpid):
    lib, name = fpid.split(':')
    return pcbnew.FootprintLoad(f'{FPDIR}/{lib}.pretty', name)


class Router:
    def __init__(self, W, H, g=0.2, layers=2, clr=0.2, margin=0.08):
        self.g = g; self.nx = int(W / g) + 1; self.ny = int(H / g) + 1; self.L = layers
        self.clr = clr; self.margin = margin
        self.own = [dict() for _ in range(layers)]  # cell -> net or -2
        self.core = [dict() for _ in range(layers)]
        self.edge = 0.5

    def cells_rect(self, x0, y0, x1, y1):
        g = self.g
        for i in range(max(0, int(math.floor(x0 / g))), min(self.nx, int(math.ceil(x1 / g)) + 1)):
            for j in range(max(0, int(math.floor(y0 / g))), min(self.ny, int(math.ceil(y1 / g)) + 1)):
                if x0 <= i * g <= x1 and y0 <= j * g <= y1:
                    yield (i, j)

    def mark(self, layer, cells, net):
        o = self.own[layer]
        for c in cells:
            v = o.get(c)
            if v is None: o[c] = net
            elif v != net: o[c] = -2

    def add_pad(self, layers, x0, y0, x1, y1, net, tw, circle=None):
        inf = self.clr + tw / 2 + self.margin
        for l in layers:
            if circle:
                cx, cy, r = circle
                cells = [c for c in self.cells_rect(cx - r - inf, cy - r - inf, cx + r + inf, cy + r + inf)
                         if math.hypot(c[0]*self.g - cx, c[1]*self.g - cy) <= r + inf]
            else:
                cells = list(self.cells_rect(x0 - inf, y0 - inf, x1 + inf, y1 + inf))
            self.mark(l, cells, net)
            if circle:
                cx, cy, r = circle
                cc = [c for c in self.cells_rect(x0, y0, x1, y1) if math.hypot(c[0]*self.g - cx, c[1]*self.g - cy) <= r - 0.08]
            else:
                sh = max(0.05, 0.22 * min(x1 - x0, y1 - y0))
                cc = list(self.cells_rect(x0 + sh, y0 + sh, x1 - sh, y1 - sh))
                if not cc:
                    cc = [(int(round((x0+x1)/2/self.g)), int(round((y0+y1)/2/self.g)))]
            for c in cc:
                self.core[l][c] = net

    def free(self, l, c, net):
        if not (0 <= c[0] < self.nx and 0 <= c[1] < self.ny): return False
        x, y = c[0]*self.g, c[1]*self.g
        if x < self.edge or y < self.edge or x > (self.nx-1)*self.g - self.edge or y > (self.ny-1)*self.g - self.edge:
            return self.core[l].get(c) == net
        k = self.core[l].get(c)
        if k is not None: return k == net
        v = self.own[l].get(c)
        return v is None or v == net

    def via_ok(self, c, net, vr):
        r = int(math.ceil((vr + 0.0) / self.g))
        for l in range(self.L):
            for di in range(-r, r + 1):
                for dj in range(-r, r + 1):
                    if math.hypot(di, dj) * self.g <= vr + 0.01:
                        if not self.free(l, (c[0]+di, c[1]+dj), net): return False
        return True

    def route(self, net, srcs, dsts, tw, via_extra=0.2, allowed_layers=None, via_cost=15):
        AL = allowed_layers or list(range(self.L))
        dst = set(dsts)
        ex = (tw - self.base_tw) / 2 + (0.08 if tw > self.base_tw + 0.01 else 0)
        r = int(math.ceil(ex / self.g))
        ext = [(a, b) for a in range(-r, r+1) for b in range(-r, r+1) if (a or b) and math.hypot(a, b)*self.g <= ex + 1e-6] if ex > 0.01 else []
        dirs = [(1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,1.414),(1,-1,1.414),(-1,1,1.414),(-1,-1,1.414)]
        tx = sum(d[1] for d in dst)/len(dst); ty = sum(d[2] for d in dst)/len(dst)
        h = lambda l, i, j: math.hypot(i - tx, j - ty) * 0.9
        pq = []; best = {}; prev = {}
        for s in srcs:
            if s[0] in AL:
                best[s] = 0; heapq.heappush(pq, (h(*s), 0, s)); prev[s] = None
        n = 0
        while pq:
            f, gc, s = heapq.heappop(pq)
            if gc > best.get(s, 1e18): continue
            if s in dst:
                path = []
                while s is not None: path.append(s); s = prev[s]
                return path[::-1]
            n += 1
            if n > getattr(self, 'limit', 150000): return None
            l, i, j = s
            nb = []
            for di, dj, c in dirs:
                t = (l, i+di, j+dj)
                if ext and not all(self.free(l, (i+di+a, j+dj+b), net) for a, b in ext): continue
                if di and dj and not (self.free(l, (i+di, j), net) and self.free(l, (i, j+dj), net)):
                    continue
                if self.free(l, t[1:], net): nb.append((t, c))
            for l2 in AL:
                if l2 != l and self.via_ok((i, j), net, via_extra):
                    nb.append(((l2, i, j), via_cost))
            for t, c in nb:
                ng = gc + c
                if ng < best.get(t, 1e18):
                    best[t] = ng; prev[t] = s; heapq.heappush(pq, (ng + h(*t), ng, t))
        return None

    def commit(self, net, path, tw, vr):
        inf = tw / 2 + self.clr + tw / 2 + self.margin
        r = int(math.ceil(inf / self.g))
        for k, (l, i, j) in enumerate(path):
            cells = [(i+di, j+dj) for di in range(-r, r+1) for dj in range(-r, r+1) if math.hypot(di, dj)*self.g <= inf]
            self.mark(l, cells, net)
            if k and path[k-1][0] != l:
                rv = int(math.ceil((vr + self.clr + tw/2 + self.margin) / self.g))
                cells = [(i+di, j+dj) for di in range(-rv, rv+1) for dj in range(-rv, rv+1) if math.hypot(di, dj)*self.g <= vr + self.clr + tw/2 + self.margin]
                for L in range(self.L): self.mark(L, cells, net)


class Board:
    def __init__(self, W, H, layers=2, track=0.25, clr=0.2, via=(0.6, 0.3), origin=(100, 100)):
        self.b = pcbnew.BOARD()
        self.b.SetCopperLayerCount(layers)
        self.W, self.H, self.layers = W, H, layers
        self.ox, self.oy = origin
        self.track, self.clr, self.via = track, clr, via
        self.nets = {}
        self.fps = {}
        ds = self.b.GetDesignSettings()
        ds.m_MinClearance = MM(0.15) if hasattr(ds, 'm_MinClearance') else None
        nc = ds.m_NetSettings.GetDefaultNetclass() if hasattr(ds.m_NetSettings, 'GetDefaultNetclass') else None
        self.cu = [pcbnew.F_Cu, pcbnew.B_Cu] if layers == 2 else [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu][:layers]
        self.netw = {}
        self.rcu = [pcbnew.F_Cu, pcbnew.B_Cu]

    def P(self, x, y):
        return pcbnew.VECTOR2I(MM(self.ox + x), MM(self.oy + y))

    def net(self, name):
        if name not in self.nets:
            n = pcbnew.NETINFO_ITEM(self.b, name); self.b.Add(n); self.nets[name] = n
        return self.nets[name]

    def place(self, p):
        fp = load_fp(p['fp'])
        fp.SetReference(p['ref']); fp.SetValue(p.get('value', ''))
        fp.SetPosition(self.P(*p['pos']))
        if p.get('side', 'F') == 'B':
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM if hasattr(pcbnew, 'FLIP_DIRECTION_TOP_BOTTOM') else False)
        fp.SetOrientationDegrees(p.get('rot', 0))
        self.b.Add(fp)
        for pad in fp.Pads():
            n = p['pins'].get(pad.GetNumber())
            if n: pad.SetNet(self.net(n))
        for k in ('LCSC', 'MPN'):
            if p.get(k.lower()):
                try:
                    fp.SetField(k, p[k.lower()])
                    f = fp.GetField(k) if hasattr(fp, 'GetField') else fp.GetFieldByName(k)
                    f.SetVisible(False)
                except Exception as e: print('field err', e)
        self.fps[p['ref']] = fp
        return fp

    def outline(self, r=0):
        pts = [(0, 0), (self.W, 0), (self.W, self.H), (0, self.H)]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            s = pcbnew.PCB_SHAPE(self.b); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(self.P(*a)); s.SetEnd(self.P(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
            self.b.Add(s)

    def text(self, t, x, y, size=1.0, layer=None):
        tx = pcbnew.PCB_TEXT(self.b); tx.SetText(t); tx.SetPosition(self.P(x, y))
        tx.SetLayer(layer or pcbnew.F_SilkS); tx.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); tx.SetTextThickness(MM(size*0.15))
        self.b.Add(tx)

    def seg(self, net, layer, a, b, w=None):
        t = pcbnew.PCB_TRACK(self.b); t.SetStart(self.P(*a)); t.SetEnd(self.P(*b))
        t.SetWidth(MM(w or self.track)); t.SetLayer(layer); t.SetNet(self.net(net)); self.b.Add(t)

    def addvia(self, net, x, y):
        v = pcbnew.PCB_VIA(self.b); v.SetPosition(self.P(x, y)); v.SetWidth(MM(self.via[0])); v.SetDrill(MM(self.via[1]))
        v.SetNet(self.net(net)); self.b.Add(v)

    def pad_info(self):
        out = []
        for fp in self.b.GetFootprints():
            for pad in fp.Pads():
                bb = pad.GetBoundingBox()
                x0 = pcbnew.ToMM(bb.GetLeft()) - self.ox; x1 = pcbnew.ToMM(bb.GetRight()) - self.ox
                y0 = pcbnew.ToMM(bb.GetTop()) - self.oy; y1 = pcbnew.ToMM(bb.GetBottom()) - self.oy
                ls = []
                for k, L in enumerate(self.rcu):
                    if pad.IsOnLayer(L): ls.append(k)
                if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    ls = [0, 1]; x0 -= 0.12; y0 -= 0.12; x1 += 0.12; y1 += 0.12
                c = pcbnew.ToMM(pad.GetPosition().x) - self.ox, pcbnew.ToMM(pad.GetPosition().y) - self.oy
                circ = None
                if pad.GetShape(pcbnew.F_Cu) == pcbnew.PAD_SHAPE_CIRCLE:
                    circ = (c[0], c[1], (x1 - x0) / 2)
                if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and min(x1-x0, y1-y0) > 1.2:
                    x0 -= 0.1; y0 -= 0.1; x1 += 0.1; y1 += 0.1
                out.append(dict(net=pad.GetNetname(), layers=ls, box=(x0, y0, x1, y1), c=c, circ=circ,
                                ref=fp.GetReference(), num=pad.GetNumber()))
        return out

    def autoroute(self, order=None, widths=None, skip=(), g=0.2, layers_for=None, fanout=(), margin=0.08):
        widths = widths or {}
        R = Router(self.W, self.H, g=g, layers=2, clr=self.clr, margin=margin); R.base_tw = self.track; R.limit = getattr(self, 'limit', 150000)
        self.R = R
        pads = self.pad_info()
        twmax = self.track
        for p in pads:
            R.add_pad(p['layers'], *p['box'], p['net'] or '__nc__%s%s' % (p['ref'], p['num']), twmax, p['circ'])
        # existing tracks/vias as obstacles
        for t in self.b.GetTracks():
            n = t.GetNetname(); w = pcbnew.ToMM(t.GetWidth())
            if t.GetClass() == 'PCB_VIA':
                c = (pcbnew.ToMM(t.GetPosition().x) - self.ox, pcbnew.ToMM(t.GetPosition().y) - self.oy)
                R.add_pad([0, 1], c[0]-w/2, c[1]-w/2, c[0]+w/2, c[1]+w/2, n, twmax, (c[0], c[1], w/2))
                continue
            L = [k for k, l in enumerate(self.rcu) if l == t.GetLayer()]
            if not L: continue
            a = (pcbnew.ToMM(t.GetStart().x) - self.ox, pcbnew.ToMM(t.GetStart().y) - self.oy)
            b = (pcbnew.ToMM(t.GetEnd().x) - self.ox, pcbnew.ToMM(t.GetEnd().y) - self.oy)
            ln = math.hypot(b[0]-a[0], b[1]-a[1]); k = max(1, int(ln / (g/2)))
            for i in range(k + 1):
                x = a[0] + (b[0]-a[0])*i/k; y = a[1] + (b[1]-a[1])*i/k
                R.add_pad(L, x-w/2, y-w/2, x+w/2, y+w/2, n, twmax, (x, y, w/2))
        nets = {}
        for p in pads:
            if p['net']: nets.setdefault(p['net'], []).append(p)
        # fanout vias for plane nets
        for p in pads:
            if p['net'] in fanout and len(p['layers']) == 1:
                cx, cy = p['c']; ok = False
                for d in (0.9, 1.1, 1.3, 1.6, 2.0):
                    for ang in range(0, 360, 45):
                        vx = cx + d*math.cos(math.radians(ang)); vy = cy + d*math.sin(math.radians(ang))
                        cell = (int(round(vx/g)), int(round(vy/g)))
                        if not R.via_ok(cell, p['net'], self.via[0]/2 + 0.05 - self.track/2): continue
                        path = R.route(p['net'], [(0,)+cell], [(0,)+c for c, v in R.core[0].items() if v == p['net'] and p['box'][0] <= c[0]*g <= p['box'][2] and p['box'][1] <= c[1]*g <= p['box'][3]], self.track, allowed_layers=[0])
                        if path is None or len(path) > d/g*1.6 + 3: continue
                        R.commit(p['net'], [(1,)+cell] + path, self.track, self.via[0]/2)
                        self.addvia(p['net'], cell[0]*g, cell[1]*g)
                        self.emit(p['net'], path, self.track, g)
                        ok = True; break
                    if ok: break
                if not ok: print('fanout failed', p['ref'], p['num'])
        names = list(order or []) + [n for n in sorted(nets, key=lambda n: len(nets[n])) if n not in (order or [])]
        failed = []
        self.narrowed = []
        for n in names:
            if n in skip or n in fanout or n not in nets or len(nets[n]) < 2: continue
            tw = widths.get(n, self.track)
            ps = nets[n]
            def cells(p):
                cs = [(l,) + c for l in p['layers'] for c, v in R.core[l].items() if v == n and p['box'][0] <= c[0]*g <= p['box'][2] and p['box'][1] <= c[1]*g <= p['box'][3]]
                return cs
            # order pads by nearest-neighbour chain
            rem = ps[1:]; tree = cells(ps[0]); done = [ps[0]]
            while rem:
                rem.sort(key=lambda p: min(math.hypot(p['c'][0]-d['c'][0], p['c'][1]-d['c'][1]) for d in done))
                p = rem.pop(0)
                dc = cells(p)
                if not dc or not tree:
                    failed.append((n, p['ref'], p['num'])); continue
                AL = layers_for.get(n) if layers_for else None
                path = R.route(n, tree, dc, tw, via_extra=max(self.via[0], tw)/2 + 0.05 - self.track/2, allowed_layers=AL)
                tw_used = tw
                if path is None and tw > self.track:
                    tw_used = self.track
                    path = R.route(n, tree, dc, self.track, via_extra=self.via[0]/2 + 0.05 - self.track/2, allowed_layers=AL)
                    if path is not None: self.narrowed.append((n, p['ref'], p['num']))
                if path is None:
                    failed.append((n, p['ref'], p['num'])); continue
                R.commit(n, path, tw_used, self.via[0]/2)
                self.emit(n, path, tw_used, g)
                tree += path + dc
                done.append(p)
        return failed

    def emit(self, n, path, tw, g):
        # simplify into straight runs
        pts = [path[0]]
        for k in range(1, len(path)):
            a = pts[-1]; b = path[k]
            if b[0] != a[0]:
                self.addvia(n, a[1]*g, a[2]*g) if a[1:] == b[1:] else None
                pts.append(b); continue
            pts.append(b)
        # collapse collinear
        segs = []
        cur = [pts[0]]
        for p in pts[1:]:
            if p[0] != cur[-1][0]:
                segs.append(cur); cur = [p]; continue
            cur.append(p)
        segs.append(cur)
        for s in segs:
            if len(s) < 2: continue
            keep = [s[0]]
            for k in range(1, len(s) - 1):
                a, b, c = keep[-1], s[k], s[k+1]
                d1 = (b[1]-a[1], b[2]-a[2]); d2 = (c[1]-b[1], c[2]-b[2])
                if d1[0]*d2[1] - d1[1]*d2[0] != 0: keep.append(b)
            keep.append(s[-1])
            for a, b in zip(keep, keep[1:]):
                self.seg(n, self.rcu[a[0]], (a[1]*g, a[2]*g), (b[1]*g, b[2]*g), tw)

    def zone(self, net, layer, inset=0.3, prio=0):
        z = pcbnew.ZONE(self.b); z.SetLayer(layer); z.SetNet(self.net(net))
        ol = z.Outline(); ol.NewOutline()
        for x, y in [(inset, inset), (self.W-inset, inset), (self.W-inset, self.H-inset), (inset, self.H-inset)]:
            ol.Append(MM(self.ox + x), MM(self.oy + y))
        z.SetLocalClearance(MM(0.25)) if hasattr(z, 'SetLocalClearance') else None
        z.SetMinThickness(MM(0.2))
        z.SetThermalReliefGap(MM(0.3)); z.SetThermalReliefSpokeWidth(MM(0.35))
        z.SetAssignedPriority(prio)
        self.b.Add(z)
        return z

    def save(self, path):
        f = pcbnew.ZONE_FILLER(self.b); f.Fill(self.b.Zones())
        pcbnew.SaveBoard(path, self.b)


def write_pro(path, track=0.2, clr=0.2, layers=2):
    pro = {
        "board": {"design_settings": {
            "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.2, "copper_text_size_h": 1.5, "copper_text_size_v": 1.5, "copper_text_thickness": 0.3, "silk_line_width": 0.15, "silk_text_size_h": 1.0, "silk_text_size_v": 1.0, "silk_text_thickness": 0.15},
            "rules": {"min_clearance": clr, "min_track_width": track, "min_via_diameter": 0.45, "min_via_annular_width": 0.13, "min_through_hole_diameter": 0.3, "min_hole_to_hole": 0.25, "min_copper_edge_clearance": 0.3, "min_silk_clearance": 0.0, "min_text_height": 0.6, "min_text_thickness": 0.1, "min_hole_clearance": 0.25, "min_microvia_diameter": 0.2, "min_microvia_drill": 0.1, "solder_mask_to_copper_clearance": 0.0, "min_resolved_spokes": 1},
            "rule_severities": {"silk_overlap": "ignore", "silk_over_copper": "warning", "silk_edge_clearance": "warning", "lib_footprint_issues": "ignore", "lib_footprint_mismatch": "ignore", "text_height": "warning", "text_thickness": "warning"},
        }},
        "meta": {"filename": "board.kicad_pro", "version": 3},
        "net_settings": {"classes": [{"name": "Default", "clearance": clr, "track_width": max(track, 0.25), "via_diameter": 0.6, "via_drill": 0.3, "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "wire_width": 6, "bus_width": 12, "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "priority": 2147483647}], "meta": {"version": 4}},
        "erc": {"rule_severities": {"lib_symbol_issues": "ignore", "lib_symbol_mismatch": "ignore", "footprint_link_issues": "ignore", "unconnected_wire_endpoint": "warning", "label_dangling": "error", "single_global_label": "ignore"}},
        "schematic": {"meta": {"version": 1}},
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
    }
    json.dump(pro, open(path, 'w'), indent=2)


def fab(d, parts, layers=2):
    fabd = os.path.join(d, 'fab'); os.makedirs(fabd, exist_ok=True)
    pcb = os.path.join(d, 'board.kicad_pcb')
    cu = 'F.Cu,B.Cu' if layers == 2 else ','.join(['F.Cu'] + [f'In{i}.Cu' for i in range(1, layers-1)] + ['B.Cu'])
    subprocess.run(['kicad-cli', 'pcb', 'export', 'gerbers', '-o', fabd + '/', '-l', cu + ',F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts', '--no-protel-ext', pcb], check=True, capture_output=True)
    subprocess.run(['kicad-cli', 'pcb', 'export', 'drill', '-o', fabd + '/', '--format', 'excellon', '--excellon-separate-th', '--generate-map', '--map-format', 'gerberx2', pcb], check=True, capture_output=True)
    subprocess.run(['kicad-cli', 'pcb', 'export', 'pos', '-o', fabd + '/pos_raw.csv', '--format', 'csv', '--units', 'mm', pcb], check=True, capture_output=True)
    # CPL
    rows = list(csv.DictReader(open(fabd + '/pos_raw.csv')))
    smt = {p['ref'] for p in parts if not p.get('tht')}
    with open(fabd + '/cpl.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        for r in rows:
            if r['Ref'] in smt:
                w.writerow([r['Ref'], r['PosX'] + 'mm', r['PosY'] + 'mm', 'Top' if r['Side'] == 'top' else 'Bottom', r['Rot']])
        # through-hole parts listed too so JLC can place/hand-solder
        for p in parts:
            if p.get('tht') and not p['ref'].startswith('#'):
                r = [x for x in rows if x['Ref'] == p['ref']]
                if r:
                    r = r[0]; w.writerow([r['Ref'], r['PosX'] + 'mm', r['PosY'] + 'mm', 'Top' if r['Side'] == 'top' else 'Bottom', r['Rot']])
    os.remove(fabd + '/pos_raw.csv')
    groups = {}
    for p in parts:
        if p['ref'].startswith('#'): continue
        k = (p.get('value', ''), p['fp'].split(':')[1], p.get('lcsc', ''))
        groups.setdefault(k, []).append(p['ref'])
    with open(fabd + '/bom.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
        for (v, fpn, l), refs in groups.items():
            w.writerow([v, ','.join(refs), fpn, l])
    # zip gerbers
    subprocess.run(f'cd {fabd} && rm -f gerbers.zip && zip -q gerbers.zip *.gbr *.drl *.gbrjob 2>/dev/null', shell=True)


def check(d):
    pcb = os.path.join(d, 'board.kicad_pcb'); sch = os.path.join(d, 'board.kicad_sch')
    r1 = subprocess.run(['kicad-cli', 'pcb', 'drc', '--schematic-parity', '--severity-error', '--format', 'json', '-o', d + '/drc.json', pcb], capture_output=True, text=True)
    r2 = subprocess.run(['kicad-cli', 'sch', 'erc', '--severity-error', '--format', 'json', '-o', d + '/erc.json', sch], capture_output=True, text=True)
    drc = json.load(open(d + '/drc.json')); erc = json.load(open(d + '/erc.json'))
    nd = len(drc.get('violations', [])); nu = len(drc.get('unconnected_items', [])); np_ = len(drc.get('schematic_parity', []))
    ne = sum(len(s.get('violations', [])) for s in erc.get('sheets', []))
    print(f'DRC errors={nd} unconnected={nu} parity={np_}  ERC errors={ne}')
    from collections import Counter
    print(Counter(v['type'] for v in drc.get('violations', [])), Counter(v['type'] for v in drc.get('schematic_parity', [])))
    print(Counter(v['type'] for s in erc.get('sheets', []) for v in s.get('violations', [])))
    return drc, erc


def build(d, title, parts, W, H, layers=2, notes=(), route_kw=None, pre=None, zones=(('GND', 'F'), ('GND', 'B')), texts=(), track=0.25, clr=0.2, prolimits=(0.2, 0.2), limit=150000):
    os.makedirs(d, exist_ok=True)
    write_pro(os.path.join(d, 'board.kicad_pro'), *prolimits, layers=layers)
    write_schematic(os.path.join(d, 'board.kicad_sch'), parts, title, notes)
    B = Board(W, H, layers=layers, track=track, clr=clr)
    B.limit = limit
    B.outline()
    for p in parts:
        if not p['ref'].startswith('#'):
            B.place(p)
    if pre: pre(B)
    failed = B.autoroute(**(route_kw or {}))
    print('route failed:', failed)
    for t in texts: B.text(*t)
    LM = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu, 'In1': pcbnew.In1_Cu, 'In2': pcbnew.In2_Cu}
    for z in zones:
        B.zone(z[0], LM[z[1]], prio=z[2] if len(z) > 2 else 0)
    B.save(os.path.join(d, 'board.kicad_pcb'))
    fab(d, parts, layers)
    check(d)
    return B, failed
