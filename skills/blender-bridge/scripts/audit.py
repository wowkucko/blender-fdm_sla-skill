"""Numbers for an assembly of parts: closed?, loose shells, thin walls, who touches whom, size, overhang.
blender -b --factory-startup --python-exit-code 1 -P audit.py -- PARTS... [--scene NAME] [--only prefix,...] [--base prefix] [--voxel 0.6] [--walls] [--nocontact]
--base Talapzat : parts with this prefix are the base; reports where the figure sticks out past its outline.
--walls         : wall thickness by ray sampling (slower; split big assemblies with --only and run 2-3 at once).
Exit code 1 and 'PROBLEM' lines when something is wrong."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *
pos, o = options(argv(), only='', scene='', base='', voxel=.6, walls=False, nocontact=False); P = load(pos, o['only'], o['scene']); bad = []
for n, (v, q) in P.items():
    op, tw = bad_edges(q); lab = pieces(len(v), q); u, c = np.unique(lab[np.unique(q)], return_counts=True); a = v[q].astype(float); vol = np.einsum('ij,ij->i', a[:, 0], np.cross(a[:, 1], a[:, 2])).sum() / 6000
    s = '%-24s %8d tris %8.1f ml  size %s  open %d  multi/flipped %d  shells %d' % (n, len(q), vol, np.ptp(v, axis=0).round(1), op, tw, len(u))
    if op or tw: bad.append('%s: open or doubled edges' % n)
    if vol < 0: bad.append('%s: inside out' % n)
    if len(u) > 1:
        k = c.argsort()[::-1][1:4]; bad.append('%s: %d separate shells, e.g. at %s' % (n, len(u), [tuple(v[lab == u[i]].mean(0).round(0).astype(int).tolist()) for i in k]))
    if o['walls']:
        from mathutils.bvhtree import BVHTree; from mathutils import Vector
        T = BVHTree.FromPolygons(v.tolist(), q.tolist()); cr = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); L = np.linalg.norm(cr, axis=1); j = np.random.default_rng(1).choice(len(q), 12000, p=L / L.sum()); p = a[j].mean(1); nn = cr[j] / L[j, None]
        th = np.array([(lambda r: r[3] + .01 if r[3] is not None else 99.)(T.ray_cast(Vector(x), Vector(y))) for x, y in zip((p - nn * .01).tolist(), (-nn).tolist())]); s += '  wall 1%%: %.2f mm, <0.4: %.2f%%, <0.6: %.2f%%' % (np.percentile(th, 1), 100 * (th < .4).mean(), 100 * (th < .6).mean())
        if (th < .4).mean() > .01: s += '  thin at %s' % [tuple(x) for x in p[th < .4][:4].round(0).astype(int).tolist()]
    print(s, flush=True)
lo = np.min([v.min(0) for v, _ in P.values()], 0); hi = np.max([v.max(0) for v, _ in P.values()], 0); print('ASSEMBLY size', (hi - lo).round(1), 'from', lo.round(1), 'tris', sum(len(q) for _, q in P.values()))
if not o['nocontact'] and len(P) > 1:
    import openvdb as vdb; h = o['voxel']; G = {}; F = {n: n for n in P}
    for n, (v, q) in P.items():
        l = np.floor(v.min(0) / h).astype(int) - 2; N = np.ceil(v.max(0) / h).astype(int) + 3 - l; g = vdb.FloatGrid.createLevelSetFromPolygons((v / h - l).astype(np.float32), triangles=q.astype(np.uint32), quads=np.empty((0, 4), np.uint32), halfWidth=2.); A = np.empty(tuple(N), np.float32); g.copyToArray(A); G[n] = (l, N, A < 0)
        if not (A < 0).any(): bad.append('%s: empty as a volume (a hole in the mesh lets it leak out)' % n)
    def find(n):
        while F[n] != n: n = F[n]
        return n
    K = list(G)
    for i, a in enumerate(K):
        r = []
        for b in K[i + 1:]:
            (la, na, A), (lb, nb, B) = G[a], G[b]; l, m = np.maximum(la, lb), np.minimum(la + na, lb + nb)
            if (m <= l).any(): continue
            s = lambda z: tuple(slice(p - q, r_ - q) for p, q, r_ in zip(l, z, m)); k = int((A[s(la)] & B[s(lb)]).sum())
            if k: r.append('%s %.0f mm3' % (b, k * h ** 3)); F[find(a)] = find(b)
        if r: print('CONTACT', a, '<->', ', '.join(r))
    gr = {}; [gr.setdefault(find(n), []).append(n) for n in K]; print('GROUPS', len(gr))
    if len(gr) > 1: bad.append('parts that touch nothing else: %s' % sorted(gr.values(), key=len)[:-1])
if o['base']:
    B = np.concatenate([v for n, (v, _) in P.items() if n.startswith(o['base'])]); F_ = [(n, v) for n, (v, _) in P.items() if not n.startswith(o['base'])]; c = (B[:, :2].min(0) + B[:, :2].max(0)) / 2; pol = lambda v: (((np.degrees(np.arctan2(v[:, 1] - c[1], v[:, 0] - c[0])) + 360) % 360 / 3).astype(int) % 120, np.hypot(*(v[:, :2] - c).T)); e = np.zeros(120); np.maximum.at(e, *pol(B)); m = 1e9
    for n, v in F_:
        k, r = pol(v); d = e[k] - r; i = d.argmin(); m = min(m, d[i])
        if d[i] < 0: bad.append('%s sticks out %.1f mm past the base at %s' % (n, -d[i], tuple(v[i].round(0).astype(int).tolist())))
    print('OVERHANG smallest reserve inside the base outline: %.1f mm' % m)
print('\n'.join('PROBLEM ' + b for b in bad) or 'ALL GOOD'); sys.exit(1 if bad else 0)
