"""Cuts a part in two along a plane and adds connectors made for FDM.
   -- part.stl outprefix --cut z=40 | --cut px py pz nx ny nz   [--type dowel] [--count 2] [--size D] [--depth L] [--gap .2] [--at u v u v ...]
Types
  dowel    octagonal sockets in both halves + separate pins that are printed LYING (layers run along the pin). The default.
  rod      round sockets for a bought rod or a piece of filament; --size is the real rod diameter
  magnet   round pockets in both halves; --size 6 --depth 2 is the magnet itself
  screw    through hole with head recess in the upper half, hole for a heat-set insert in the lower one; --size 3 (M3) --insert 4.0 --depth 6 --grip 6
  peg      peg fixed to the lower half (or --peg-on upper). Its layers lie across it, so it is weak: at least 5 mm, only when that half prints with the peg up
  dovetail sliding rail; prints without support when the slide direction stands upright, open end of the slot down; --slide u|v, --size = neck width
  none     flat cut, for glue
Sockets end in a 45 degree roof and have a chamfered mouth, so both halves can be printed lying on the cut face without support inside.
--main-only: when the plane also crosses something else (an arm beside the neck), only the biggest piece is separated; the rest stays with the other half.
--upright: the halves print with the cut face standing upright (z up); dowel and rod sockets become teardrops that point up.
Writes <out>_lower.stl, <out>_upper.stl (assembled coordinates), <out>_pins.stl (print pose) and <out>.connectors.json; checks closure, collisions and the gap."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flib import *; from mathutils import Vector
P, o = args(); T0 = time.time(); M = load(P[0]); out = P[1]; shells0 = need_solid(*M, os.path.basename(P[0])); kind = o.get('type', 'dowel'); gap = float(o.get('gap', .2)); count = int(o.get('count', 2)); up = bool(o.get('upright')); bad = []
KINDS = ('dowel', 'rod', 'magnet', 'screw', 'peg', 'dovetail', 'none')
if kind not in KINDS: raise SystemExit('--type must be one of ' + ', '.join(KINDS))
c = o.get('cut')
if c is None or c is True: raise SystemExit('--cut is missing, e.g. --cut z=40')
if isinstance(c, str):
    k = 'xyz'.index(c[0].lower()); n = np.eye(3)[k]; p0 = n * float(c.split('=')[1])
else: q = np.array([float(x) for x in c]); p0, n = q[:3], q[3:6] / np.linalg.norm(q[3:6])
# cut frame: rows u, v, w; w = cut normal, v = as much "up" (or "back") as possible
a = np.array((0, 0, 1.)) if abs(n[2]) < .9 else np.array((0, 1., 0)); v_ = a - n * (a @ n); v_ /= np.linalg.norm(v_); R = np.stack([np.cross(v_, n), v_, n]); v = (M[0] - p0) @ R.T; F = M[1]
if not (v[:, 2].min() < -.5 and v[:, 2].max() > .5): raise SystemExit('the plane does not cut the part')
B = [(np.min([v[:, i].min() for i in range(3)]) - 50), (np.max([v[:, i].max() for i in range(3)]) + 50)]; big = np.array([(B[0], B[0]), (B[1], B[0]), (B[1], B[1]), (B[0], B[1])]); body = (v, F)
lower, upper = boolean(body, prism(big, B[0], 0), 'INTERSECT'), boolean(body, prism(big, 0, B[1]), 'INTERSECT')
section = None
if o.get('main-only'):
    L = shells(*upper); q = L[upper[1][:, 0]]; ids = np.unique(q); piece = lambda i: (lambda f: (lambda u, j: (upper[0][u], j.reshape(-1, 3).astype(np.int32)))(*np.unique(f, return_inverse=True)))(upper[1][q == i])
    ids = sorted(ids, key=lambda i: -(q == i).sum() if len(ids) > 40 else -volume(*piece(i))); main = piece(ids[0])
    for i in ids[1:]: lower = boolean(lower, piece(i), 'UNION')
    upper = main; section = main

# room for connectors: distance to the nearest outside, over the whole depth of the connector
size = float(o['size']) if 'size' in o else None; dep = {'dowel': 8., 'rod': 8., 'magnet': 2., 'screw': 6., 'peg': 6., 'dovetail': 4., 'none': 1.}[kind] if 'depth' not in o else float(o['depth']); WALL = 1.6
def room(d0, d1):
    h = max(.3, max(np.ptp(v[:, 0]), np.ptp(v[:, 1])) / 500); lo = np.array([v[:, 0].min() - 2 * h, v[:, 1].min() - 2 * h, d0]); m = np.array([int(np.ceil(np.ptp(v[:, 0]) / h)) + 5, int(np.ceil(np.ptp(v[:, 1]) / h)) + 5, int(np.ceil((d1 - d0) / h)) + 1]); s = (dense(level(v, F, lo, h), m) < 0)
    if section is not None: s &= dense(level(*section, (lo[0], lo[1], .3), h), (m[0], m[1], 1)) < 0
    s = s.all(2); D = np.zeros(s.shape); e = s & ~(np.roll(s, 1, 0) & np.roll(s, -1, 0) & np.roll(s, 1, 1) & np.roll(s, -1, 1))
    if s.any():
        t = tree(np.c_[np.argwhere(e) * h, np.zeros(e.sum())]); i = np.argwhere(s); D[s] = [t.find((x, y, 0))[2] for x, y in (i * h).tolist()]
    return D, h, lo
spots = []; D = None
if kind != 'none':
    D, h, lo = room(-dep - 2, dep + 2) if kind not in ('screw', 'dovetail') else room(-dep - 2, 2)
    if size is None:
        w = 2 * D.max()                                   # narrowest width of the section at its thickest place
        size = {'dowel': np.clip(w / 3, 4, 10), 'peg': np.clip(w / 3, 5, 12), 'rod': 1.75, 'magnet': 6., 'screw': 3., 'dovetail': np.clip(w / 3, 5, 25)}[kind]
        size = round(float(size) * 2) / 2 if kind != 'rod' else size
    if kind in ('dowel', 'rod', 'peg'): D, h, lo = room(-dep - .35 * (size + 1) - 1, dep + .35 * (size + 1) + 1)      # again, now with the real length including the roof
    need = {'dowel': size / 2 / np.cos(np.pi / 8) + gap, 'peg': size / 2 / np.cos(np.pi / 8) + gap, 'rod': size / 2 + .2, 'magnet': size / 2 + .1, 'screw': size + .1, 'dovetail': size / 2}[kind] * (2 ** .5 if up and kind in ('dowel', 'rod') else 1) + WALL
    if 'at' in o: q = floats(o, 'at', []); spots = [tuple(q[i:i + 2]) for i in range(0, len(q), 2)]
    else:
        E = D.copy(); I = np.stack(np.meshgrid(*[np.arange(k) * h + l for k, l in zip(D.shape, lo[:2])], indexing='ij'), -1)
        for k in range(1 if kind == 'dovetail' else count):
            ok = D >= need
            if spots: ok &= np.min([np.hypot(*(I - s).transpose(2, 0, 1)) for s in spots], 0) > 2 * need
            if not ok.any(): break
            # first one at the far side of the usable area, the next as far away as possible: a long base resists turning
            if kind == 'dovetail' or count == 1: s = E - .05 * np.hypot(*(I - I[ok].mean(0)).transpose(2, 0, 1)); s[~ok] = -99
            elif not spots: g = I[ok].mean(0); s = np.hypot(*(I - g).transpose(2, 0, 1)) + .5 * D; s[~ok] = -1
            else: s = np.min([np.hypot(*(I - q).transpose(2, 0, 1)) for q in spots], 0) + .5 * D; s[~ok] = -1
            spots.append(tuple(I[np.unravel_index(s.argmax(), s.shape)]))
    if not spots: raise SystemExit('PROBLEM no room for a %s of %.1f mm (it needs %.1f mm around its axis over %.0f mm depth, the best place has %.1f). Smaller --size or --depth, another cut, or --type rod --size 1.75 (a piece of filament)' % (kind, size, need, dep, D.max()))
    if 'at' not in o and kind not in ('dovetail',) and len(spots) < count: print('NOTE only %d of %d connectors fit' % (len(spots), count))

def ring(w, at): return ngon(w, 8 if kind in ('dowel', 'peg') else 32, at)
def tear(w, at, sgn=1):                                   # teardrop: circle or octagon with a 45 degree peak towards +v (printed upwards)
    t = np.radians(np.linspace(135, 405, 25)); r = w / 2 / (np.cos(np.pi / 8) if kind == 'dowel' else 1); return np.r_[np.c_[np.cos(t), np.sin(t)] * r, [[0, r * 2 ** .5]]] + at
def socket(w, L, at, sign, roof=True):
    """hole of width w and depth L going down (sign -1) or up (+1), 45 degree roof, chamfered mouth"""
    f = tear if up and kind in ('dowel', 'rod') else ring; ch = min(.6, w / 4); tip = .35 * w if roof else 0; r = [(f(w + 2 * ch, at), -1.), (f(w + 2 * ch, at), 0.), (f(w, at), ch), (f(w, at), L)]
    if roof: r.append((f(w - 2 * tip, at), L + tip))
    s, t = stack(r)
    if sign < 0: s = s * (1, 1, -1); t = t[:, ::-1]
    return s, t
jobs = dict(lower=[], upper=[]); sep = min([np.hypot(*np.subtract(a, b)) for i, a in enumerate(spots) for b in spots[:i]] or [1e9])
def cut(half, t, op='DIFFERENCE'): jobs[half].append((op, t))
def work(half, m):                                        # connectors that stand apart go into one Boolean
    for op in ('UNION', 'DIFFERENCE'):
        t = [x for k, x in jobs[half] if k == op]
        if t and sep > 2 * need: t = [join(t)]
        for x in t: m = boolean(m, x, op)
    return m
pins = []; inplace = []
for s in spots:
    s = np.array(s)
    if kind == 'dowel':
        w = size + 2 * gap; cut('lower', socket(w, dep, s, -1)); cut('upper', socket(w, dep, s, 1)); L = dep - .5; e = .8
        pin = stack([(ngon(size - 2 * e, 8, s), -L), (ngon(size, 8, s), -L + e), (ngon(size, 8, s), L - e), (ngon(size - 2 * e, 8, s), L)]); inplace.append(pin); q = pin[0] - (*s, 0); pins.append((np.c_[q[:, 0], -q[:, 2], q[:, 1] + size / 2], pin[1]))       # lying on one flat
    elif kind == 'rod': w = size + .4; cut('lower', socket(w, dep, s, -1)); cut('upper', socket(w, dep, s, 1))
    elif kind == 'magnet': w = size + .2; cut('lower', socket(w, dep + .2, s, -1, False)); cut('upper', socket(w, dep + .2, s, 1, False))
    elif kind == 'screw':
        ins = float(o.get('insert', {2: 3.2, 2.5: 3.6, 3: 4., 4: 5.6}.get(size, size * 1.35))); grip = float(o.get('grip', 6)); cut('lower', socket(ins, dep, s, -1)); cut('upper', stack([(ring(size + .4, s), -1), (ring(size + .4, s), grip), (ring(2 * size + .4, s), grip), (ring(2 * size + .4, s), B[1])]))
    elif kind == 'peg':
        on_up = o.get('peg-on') == 'upper'; g = -1 if on_up else 1; L = dep - .5; r = [(ngon(size + 1.6, 8, s), -1.), (ngon(size + 1.6, 8, s), 0.), (ngon(size, 8, s), .8), (ngon(size - .2, 8, s), L - 1), (ngon(size - 2, 8, s), L)]; pg = stack(r)
        w = size + 2 * gap; hl = stack([(ngon(w + 2.2, 8, s), -1.), (ngon(w + 2.2, 8, s), 0.), (ngon(w, 8, s), 1.1), (ngon(w, 8, s), dep), (ngon(w * .3, 8, s), dep + .35 * w)])
        if g < 0: pg, hl = [(x[0] * (1, 1, -1), x[1][:, ::-1]) for x in (pg, hl)]; cut('upper', pg, 'UNION'); cut('lower', hl)
        else: cut('lower', pg, 'UNION'); cut('upper', hl)
    elif kind == 'dovetail':
        ax = {'u': 0, 'v': 1}[o.get('slide', 'v')]; H = dep; fl = H * np.tan(np.radians(30)); r0 = v[:, ax]; stop = s[ax] + (r0.max() - s[ax]) * .4 if 'stop' not in o else float(o['stop'])
        def rail(g, e0, e1):
            hw = size / 2 + g; k = 1 + (g > 0); pts = np.array([(-hw, -k), (hw, -k), (hw, 0), (hw + fl, H + g), (-hw - fl, H + g), (-hw, 0)]); x = np.array([(q[0], q[1]) for q in pts])
            # outline in (across, w), swept along the slide axis; the slot ends in a 45 degree roof
            r = [(x, e0), (x, e1)]; y = x.copy(); y[3:5] = [(hw, .02), (-hw, .02)]; i, t = stack(r + [(y, e1 + H + g)] if g > 0 else r); w3 = np.empty_like(i); w3[:, 1 - ax] = i[:, 0] + s[1 - ax]; w3[:, 2] = i[:, 1]; w3[:, ax] = i[:, 2]
            return (w3, t) if volume(w3, t) > 0 else (w3, t[:, ::-1])
        rl = boolean(rail(0, B[0], stop - gap), body, 'INTERSECT'); cut('lower', rl, 'UNION'); cut('upper', rail(gap, B[0], stop))

if spots: lower, upper = work('lower', lower), work('upper', upper)

# checks
def report(name, m):
    s = soundness(*m); print('%-6s %8d triangles %8.1f ml, shells %d, open %d, multi %d, turned %d' % (name, len(m[1]), volume(*m), *s))
    if s[1] or s[2] or s[3]: bad.append('%s is not closed' % name)
    if s[0] > max(1, shells0): bad.append('%s falls into %d pieces: move or tilt the plane, or use --main-only' % (name, s[0]))
def weld(m):                                              # through STL precision and back, the way the slicer will see it
    q, i, j = np.unique(np.round(m[0].astype(f32), 5), axis=0, return_index=True, return_inverse=True); f = j.ravel()[m[1]]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; return q.astype(float), f.astype(np.int32)
lower, upper = weld(lower), weld(upper); report('lower', lower); report('upper', upper)
def clash(a, b): r = boolean(a, b, 'INTERSECT'); return abs(volume(*r)) * 1000 if len(r[1]) else 0.
def near(m, a): c = m[0][m[1]]; k = ((c.max(1) > a[0].min(0) - 2) & (c.min(1) < a[0].max(0) + 2)).all(1); return m[0], m[1][k]
def closest(a, b, sel): u, g = near(b, a); i, g = np.unique(g, return_inverse=True); t = bvh(u[i], g.reshape(-1, 3)); d = [t.find_nearest(Vector(x))[3] for x in a[0][sel].tolist()]; return min(d) if d else 0
x = clash(lower, upper); print('lower/upper overlap %.3f mm3' % x); bad += ['the halves overlap by %.2f mm3' % x] if x > .05 else []
for i, p in enumerate(inplace):
    x = clash(p, lower) + clash(p, upper); m = p[0][:, 2] < 0; g = min(closest(p, lower, m), closest(p, upper, ~m)); print('pin %d: overlap %.3f mm3, smallest gap %.2f mm' % (i + 1, x, g)); bad += ['pin %d collides' % (i + 1)] if x > .05 or g < gap * .7 else []
back = lambda m: (m[0] @ R + p0, m[1]); save(out + '_lower.stl', *back(lower)); save(out + '_upper.stl', *back(upper)); area = ((dense(level(v, F, (v[:, 0].min() - 1, v[:, 1].min() - 1, 0), .5), (int(np.ptp(v[:, 0]) * 2) + 5, int(np.ptp(v[:, 1]) * 2) + 5, 1)) < 0).sum()) / 4
if pins:
    k = int(np.ceil(len(pins) ** .5)); save(out + '_pins.stl', *join([(q[0] + ((i % k) * (size + 6), (i // k) * (2 * dep + 6), 0), q[1]) for i, q in enumerate(pins)]))
json.dump(dict(type=kind, size=size, depth=dep, gap=gap, plane=dict(point=p0.tolist(), normal=n.tolist()), at=[(np.array((*s, 0)) @ R + p0).tolist() for s in spots]), open(out + '.connectors.json', 'w'))
if kind != 'none': print('%s: %d x %.2f mm, depth %.1f mm, gap %.2f mm per side, at (u v) %s' % (kind, len(spots), size, dep, {'magnet': .1, 'rod': .2, 'screw': .2}.get(kind, gap), ' '.join('%.1f %.1f' % tuple(s) for s in spots)))
if kind == 'peg': print('NOTE the %s half has to print with its peg pointing up' % ('upper' if o.get('peg-on') == 'upper' else 'lower'))
print('cut face %.0f mm2' % area, '|', 'OK' if not bad else 'PROBLEM ' + '; '.join(bad), '| %.0fs' % (time.time() - T0)); sys.exit(1 if bad else 0)
