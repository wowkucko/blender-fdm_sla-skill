"""Small test print that finds the right connector gap for a filament.   -- coupon.stl [--size 6] [--gaps .1 .15 .2 .25 .3 .4]
A block with one octagonal socket per gap, sockets open at the top, and one lying pin beside it. Notches in the front edge number the sockets: 1 notch = the first gap."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flib import *
P, o = args(); d = float(o.get('size', 6)); G = floats(o, 'gaps', (.1, .15, .2, .25, .3, .4)); pit = d + 6; L = pit * len(G); D = 8.; H = D + 2 + d / 4; W = d + 9
rect = lambda x0, x1, y0, y1: np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]); b = prism(rect(0, L, 0, W), 0, H)
for i, g in enumerate(G):
    c = (pit * (i + .5), W / 2 + .8); w = d + 2 * g; b = boolean(b, stack([(ngon(w, 8, c), H - D), (ngon(w, 8, c), H - .6), (ngon(w + 1.2, 8, c), H), (ngon(w + 1.2, 8, c), H + 1)]), 'DIFFERENCE')
    for k in range(i + 1): x = c[0] + (k - i / 2) * 1.8; b = boolean(b, prism(rect(x - .5, x + .5, -1, 1.), 1, H + 1), 'DIFFERENCE')
n = 2 * D; p = stack([(ngon(d - 1.6), 0), (ngon(d), .8), (ngon(d), n - .8), (ngon(d - 1.6), n)]); q = np.c_[p[0][:, 2], p[0][:, 0], p[0][:, 1] + d / 2]; f = p[1]; f = f if volume(q, f) > 0 else f[:, ::-1]; m = join([b, (q + (0, -d - 4, 0), f)]); s = soundness(*m); save(P[0], *m, 'gap test, mm')
print('gaps per side, left to right (1, 2, 3 ... notches):', ' '.join('%.2f' % g for g in G), '| size %s mm |' % np.ptp(m[0], axis=0).round(0), 'OK' if s == (2, 0, 0, 0) else 'PROBLEM %s' % (s,)); sys.exit(s != (2, 0, 0, 0))
