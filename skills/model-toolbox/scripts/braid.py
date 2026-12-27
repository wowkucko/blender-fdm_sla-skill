"""Hair braid along a line, as one closed solid.
-- out.stl --points x y z x y z ... | --points-file p.json  [--width 6] [--tip .55] [--pitch 1.7] [--strands 3] [--hairs 7] [--groove .07] [--tail 10] [--band 2.5] [--voxel .1] [--picture p.png]
points: centre line in mm from the root to the end (a smooth line is laid through them). width: braid width at the root, --tip: factor at the end. pitch: length of one full
crossing pattern in widths. hairs/groove: hair grooves on every strand and their depth relative to the strand. tail: loose tuft after the band (0 = none). Prints whether it is closed."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tlib import *; import json
pos, o = args(points=[0.], points_file='', width=6., tip=.55, pitch=1.7, strands=3, hairs=7, groove=.07, tail=10., band=2.5, voxel=.1, picture='')
P = json.load(open(o['points_file'])) if o['points_file'] else np.array(o['points']).reshape(-1, 3); n0 = 40; _, _, _, _, L, _ = path(P, n0); n = int(L / max(o['width'] * .05, .15)) + 20; x, t, A, B, L, s = path(P, n); W = o['width'] * (1 + (o['tip'] - 1) * s / L)
ph = np.r_[0, np.cumsum(np.diff(s) / (o['pitch'] * (W[1:] + W[:-1]) / 2))] * 2 * np.pi; K = o['strands']; parts = []; sides = max(28, o['hairs'] * 6)
for k in range(K):      # every strand swings sideways once per pattern and twice as fast up and down: the three-strand plait
    a = ph + 2 * np.pi * k / K; c = x + A * (np.sin(a) * W * .27)[:, None] + B * (np.sin(2 * a) * W * .13)[:, None]; g = np.arange(sides) * 2 * np.pi / sides
    r = W[:, None] * .235 * (1 - o['groove'] * (1 + np.cos(o['hairs'] * g[None] + s[:, None] / W[:, None] * .8 + k * 2.1)) / 1.); parts.append(tube(c, r, sides))
e, d = x[-1], t[-1]; w = W[-1]
if o['band'] > 0:
    u = np.linspace(-.5, .5, 24); parts.append(tube(e + d * (u * o['band'])[:, None], w * .47 * (1 + .12 * np.cos(u * 6 * np.pi)) * np.sqrt(np.clip(1.02 - (2 * u) ** 8, .05, 1)), 32))
if o['tail'] > 0:
    rng = np.random.default_rng(3); u = np.linspace(0, 1, 40)
    for i in range(9):
        q = rng.uniform(0, 2 * np.pi); R = w * (.0 if i == 0 else .22); off = A[-1] * np.cos(q + i * .7) * R + B[-1] * np.sin(q + i * .7) * R; l = o['tail'] * (1 if i == 0 else rng.uniform(.7, 1.)); c = e + d * (u * l)[:, None] + off[None] * (.6 + 1.1 * np.sin(u * np.pi * .8))[:, None]
        g = np.arange(20) * 2 * np.pi / 20; parts.append(tube(c, w * .2 * (np.clip(1 - u ** 2.2, .0, 1) ** .8 * .9 + .08)[:, None] * (1 - .09 * (1 + np.cos(4 * g[None] + 5 * u[:, None]))), 20))
v, f = join(parts); v, f = fuse(v, f, o['voxel']); save(pos[0], v, f); ok = report('braid %.0f mm long' % L, v, f)
if o['picture']: picture(o['picture'], [(v, f, (.55, .4, .28))], ((-90, 5), (0, 5), (90, 25)))
done(ok)
