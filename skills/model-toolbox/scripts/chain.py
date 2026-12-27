"""Chains and ropes along a line, and chain mail (European 4-in-1, rings from the Plume ALFATORA add-on) laid on a body.
chain: -- out.stl --kind chain|anchor --points x y z ... | --points-file p.json  --size 1.2 [--closed] [--fuse .1]
rope:  -- out.stl --kind rope --points ... --size 3 [--strands 3]                     (always one solid)
mail:  -- out.stl --kind mail --points (closed outline, 3 or more points) --size .8 [--ar 4] [--tight 50] [--drape body.stl --offset .3 --turn 0] [--fuse .1]
size = wire or rope thickness in mm. Resin: wire 0.8 mm or more, 1 mm is safer. FDM: no fine chains, use a rope or a relief.
--fuse VOXEL melts the pieces into one solid for a static figure; without it they stay separate and the script measures whether neighbours touch.
--drape: draw the outline in a plane in front of the body, looking along +y after turning the body by --turn degrees; the mail is bent onto the skin and stays linked.
For a static figure sink it with --offset -.3 so that the rings grow into the body (overlapping closed shells are fine for slicers)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tlib import *; import json
pos, o = args(kind='chain', points=[0.], points_file='', size=1.2, closed=False, fuse=0., strands=3, ar=4., tight=50., drape='', offset=.3, turn=0., picture='')
P = np.array(json.load(open(o['points_file'])) if o['points_file'] else o['points'], float).reshape(-1, 3); d = o['size']; k = o['kind']; body = None
def ring(L, W, sides=14, n=64, stud=0.):
    """closed link: long side x, inner length L, inner width W, wire d; optional bar across the middle"""
    r = (W + d) / 2; s = max(0, (L - W) / 2); u = np.arange(n) / n * (4 * s + 2 * np.pi * r); q = []
    for a in u:
        if a < 2 * s: q.append((-s + a, -r))
        elif a < 2 * s + np.pi * r: b = -np.pi / 2 + (a - 2 * s) / r; q.append((s + r * np.cos(b), r * np.sin(b)))
        elif a < 4 * s + np.pi * r: q.append((s - (a - 2 * s - np.pi * r), r))
        else: b = np.pi / 2 + (a - 4 * s - np.pi * r) / r; q.append((-s + r * np.cos(b), r * np.sin(b)))
    q = np.array(q); t = np.roll(q, -1, 0) - np.roll(q, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; m = np.stack([t[:, 1], -t[:, 0]], 1); g = np.arange(sides) * 2 * np.pi / sides
    v = np.concatenate([(q[:, None] + m[:, None] * np.cos(g)[None, :, None] * d / 2), np.broadcast_to((np.sin(g) * d / 2)[None, :, None], (n, sides, 1))], 2).reshape(-1, 3); i = np.arange(n)[:, None]; j = np.arange(sides)[None]; a, b, c, e = i * sides + j, i * sides + (j + 1) % sides, (i + 1) % n * sides + (j + 1) % sides, (i + 1) % n * sides + j
    f = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, e], -1).reshape(-1, 3)]); f = f if volume(v, f) > 0 else f[:, ::-1]
    return join([(v, f), tube(np.linspace((0, -r, 0), (0, r, 0), 6), stud / 2, 14)]) if stud else (v, f)
if k in ('chain', 'anchor'):
    L, W, lo, hi, st = (3.2, 2., 2.62, 3.12, 0) if k == 'chain' else (4., 1.6, 3.33, 3.9, .6); Q = np.vstack([P, P[:1]]) if o['closed'] else P; x, t, A, B, ln, u = path(Q, 2000); n = max(2, int(np.ceil(ln / (hi * d)))); n += n % 2 if o['closed'] else 0; p = ln / n
    if p < lo * d: raise SystemExit('the line is too short for this size: %.1f mm for %d links' % (ln, n))
    s = (np.arange(n) + .5) * p; L = p / d - .12 if o['fuse'] else L; lv, lf = ring(L * d, W * d, stud=st * d); S = []      # fused links must touch
    for i, q in enumerate(s):      # each link follows the chord between its two contact points, every second one turned by 90 degrees
        a, b = [np.array([np.interp(np.clip(q + w * p / 2, 0, ln), u, x[:, c]) for c in range(3)]) for w in (-1, 1)]; e = b - a; e /= np.linalg.norm(e); h = np.searchsorted(u, q).clip(0, len(u) - 1); m = A[h] - e * (A[h] @ e); m /= np.linalg.norm(m); m2 = np.cross(e, m); m, m2 = (m, m2) if i % 2 == 0 else (m2, -m); S.append(((a + b) / 2 + lv @ np.array([e, m, m2]), lf))
    v, f = join(S); own = np.repeat(np.arange(n), len(lv)); print('%s: %.0f mm, %d links, spacing %.2f mm, link %.1f x %.1f mm' % (k, ln, n, p, (L + 2) * d, (W + 2) * d))
elif k == 'rope':
    n = int(max(60, path(P, 50)[4] / (d * .06))); x, t, A, B, ln, u = path(P, n); K = o['strands']; a = d / 2 / (1 + np.sin(np.pi / K)); r = a * np.sin(np.pi / K); S = []
    for i in range(K):
        w = u / (d * 3.) * 2 * np.pi + i * 2 * np.pi / K; g = np.arange(36) * 2 * np.pi / 36; S.append(tube(x + A * (np.cos(w) * a)[:, None] + B * (np.sin(w) * a)[:, None], r * 1.06 * (1 - .05 * (1 + np.cos(6 * g[None] - w[:, None] * 2.2))), 36))
    S.append(tube(x, a * .5, 16)); v, f = join(S); o['fuse'] = o['fuse'] or max(.05, d / 40); print('rope: %.0f mm, %d strands' % (ln, K))
elif k == 'mail':
    empty(); addon('plume'); c = curve('line', P, True); X = bpy.context; X.view_layer.objects.active = c; c.select_set(True); bpy.ops.object.alfatora_mail_add(); g = c.alfatora_mail; g.ar = o['ar']; g.serrage = o['tight']; g.edge = 'INSIDE'; g.wire = d
    if g.message: raise SystemExit('mail: ' + g.message)
    bpy.ops.object.alfatora_mail_apply(); v, f = tris(X.view_layer.objects.active.data); v = v.astype(float)
    if o['drape']:
        a = np.radians(o['turn']); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); bv, bf = load(o['drape']); bv = bv @ R.T; body = (bv, bf); T = BVHTree.FromPolygons(bv.tolist(), bf.tolist()); far = bv[:, 1].min() - 50; y0 = (v[:, 1].max() + v[:, 1].min()) / 2; H = (v[:, 1].max() - v[:, 1].min()) / 2 + o['offset']; st = d * .8
        ix = np.arange(int(v[:, 0].min() / st) - 2, int(v[:, 0].max() / st) + 3); iz = np.arange(int(v[:, 2].min() / st) - 2, int(v[:, 2].max() / st) + 3); D = np.full((len(ix), len(iz)), np.nan)
        for i, a1 in enumerate(ix):
            for j, b1 in enumerate(iz):
                h = T.ray_cast(Vector((a1 * st, far, b1 * st)), Vector((0, 1, 0)))
                if h[0] is not None: D[i, j] = h[0].y
        gone = np.isnan(D)
        E = D.copy()
        for _ in range(3): Z = np.pad(E, 1, mode='edge'); E = np.nanmin(np.stack([Z[1 + a:Z.shape[0] - 1 + a, 1 + b:Z.shape[1] - 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)]), 0) if _ == 0 else np.nanmean(np.stack([Z[1 + a:Z.shape[0] - 1 + a, 1 + b:Z.shape[1] - 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)]), 0)      # small bumps are bridged like real mail
        gx, gz = np.gradient(E, st); N = np.stack([gx, -np.ones_like(E), gz], -1); N /= np.linalg.norm(N, axis=-1)[..., None]
        def samp(G, q): fx = np.clip(q[:, 0] / st - ix[0], 0, len(ix) - 1.001); fz = np.clip(q[:, 2] / st - iz[0], 0, len(iz) - 1.001); i, j = fx.astype(int), fz.astype(int); a, b = fx - i, fz - j; a, b = (a[:, None], b[:, None]) if G.ndim == 3 else (a, b); return G[i, j] * (1 - a) * (1 - b) + G[i + 1, j] * a * (1 - b) + G[i, j + 1] * (1 - a) * b + G[i + 1, j + 1] * a * b
        l = shells(len(v), f); y = samp(E, v); nn = samp(N, v); off = np.isnan(y) | np.isnan(nn).any(1) | (nn[:, 1] > -.35); bad = np.unique(l[off]); v = np.where(off[:, None], v, np.c_[v[:, 0], y, v[:, 2]] + nn * (H + (y0 - v[:, 1]))[:, None]); keep = ~np.isin(l[f[:, 0]], bad); total = len(np.unique(l[f[:, 0]])); f = f[keep]
        if not len(f): raise SystemExit('the outline does not lie in front of the body')
        print('rings on the body: %d of %d (left out where the surface turns away; use --turn for the sides and join the pieces)' % (len(np.unique(l[f[:, 0]])), total)); w, i = np.unique(f, return_inverse=True); v, f = v[w], i.reshape(-1, 3); v = v @ R; body = (bv @ R, bf)
        A0 = BVHTree.FromPolygons(body[0].tolist(), bf.tolist()); q = v[::5]; sd = np.array([(Vector(x) - h[0]).dot(h[1]) for x in q.tolist() for h in (A0.find_nearest(x),)]); print('distance to the skin: min %.2f, median %.2f mm' % (sd.min(), np.median(sd)))
        if o['offset'] < 0: g = shells(len(v), f)[::5]; print('rings anchored in the body: %d of %d' % (len(np.unique(g[sd < -.03])), len(np.unique(g))))
else: raise SystemExit('unknown kind ' + k)
if volume(v, f) < 0: f = f[:, ::-1]
ok = report(k, v, f); l = own if k in ('chain', 'anchor') else shells(len(v), f); ids = np.unique(l[f[:, 0]])
if k != 'rope' and len(ids) > 1:
    G = {i: f[l[f[:, 0]] == i] for i in ids[:400]}; V = {i: v[l == i] for i in G}; ce = np.array([V[i].mean(0) for i in G]); I = list(G); ext = np.ptp(V[I[0]], 0).max(); tr = {}; cross = 0; best = 9e9
    def tree(i): return tr.setdefault(i, None) or tr.__setitem__(i, BVHTree.FromPolygons(v.tolist(), G[i].tolist())) or tr[i]
    for a in range(min(len(I), 40)):
        for b in np.flatnonzero(np.linalg.norm(ce - ce[a], axis=1) < ext * 1.5):
            if b > a: cross += bool(tree(I[a]).overlap(tree(I[b]))); best = min(best, min(tree(I[b]).find_nearest(x)[3] for x in V[I[a]][::4].tolist()))
    print('pieces %d, first %d checked: %d pairs run into each other, closest distance %.2f mm%s' % (len(ids), min(len(I), 40), cross, best, '' if o['fuse'] or best > .15 else '  <- will stick together in print; use --fuse or a larger --size')); ok &= bool(o['fuse']) or cross == 0
if o['fuse']: v, f = fuse(v, f, o['fuse']); ok = report('fused', v, f)
save(pos[0], v, f)
if o['picture']: picture(o['picture'], [(v, f, (.62, .62, .66))] + ([(*body, (.5, .36, .28))] if body else []), ((-90, 5), (-40, 25)))
done(ok)
