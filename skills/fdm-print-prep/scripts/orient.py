"""Which way up needs the least support?   -- part.stl [--load x y z] [--dirs 80] [--pick N --write out.stl]
Tries the big flat faces, the six axes and an even spread of directions. --load = direction in which the part is pulled or bent open: that should
run ALONG the layers, so directions with the layers across it cost extra. Prints a shortlist; --pick N writes number N in its print pose (z=0 on the plate)
and <out>.pose.json (p' = R p - o); --pick 1 2 3 writes several, as out.stl, out_2.stl, out_3.stl. A shortlist, not a verdict: compare the best two or three with check.py and slice.py."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flib import *
P, o = args(); T0 = time.time(); v, f = load(P[0]); A = v[f]; n = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]); ar = np.linalg.norm(n, axis=1) / 2; ok = ar > 1e-9; n = n / (2 * ar[:, None] + 1e-12); C = A.mean(1); V = volume(v, f) * 1000
# candidate "down" directions: normals of flat areas, axes, even spread
D = []; key = np.round(n * 25).astype(int); u, inv = np.unique(key, axis=0, return_inverse=True); s = np.bincount(inv.ravel(), ar * ok)
for i in np.argsort(s)[::-1][:14]:
    if s[i] > .004 * ar.sum(): D.append(u[i] / np.linalg.norm(u[i]))
flat = len(D); D += list(np.r_[np.eye(3), -np.eye(3)]); k = int(o.get('dirs', 80)); i = np.arange(k) + .5; z = 1 - 2 * i / k; a = i * 2.399963; D += list(np.c_[np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z]); U = []
for d in D:
    if all(d @ q < .985 for q in U): U.append(np.asarray(d, float))
load_ = np.array(floats(o, 'load', (0, 0, 0))); load_ = load_ / (np.linalg.norm(load_) + 1e-12); h = max(.5, np.ptp(v, axis=0).max() / 110); R_ = []; hull = corners(v); cv, cf = coarse(v, f, h / 2) if len(f) > 60000 else (v, f)
def turn(d):
    """rotation that puts direction d straight down, then the smallest footprint"""
    w = -d; x = np.cross((0, 1., 0) if abs(w[1]) < .9 else (1., 0, 0), w); x /= np.linalg.norm(x); F = np.stack([x, np.cross(w, x), w]); q = (hull @ F.T)[:, :2]
    r = lambda t: np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]); t = min(np.radians(range(0, 90, 3)), key=lambda t: np.prod(np.ptp(q @ r(t).T, axis=0))); G = np.eye(3); G[:2, :2] = r(t); return G @ F
for d in U:
    R = turn(d); p = cv @ R.T; lo = p.min(0); H = np.ptp(p, axis=0); m = np.ceil(H / h).astype(int) + 3; S = dense(level(p, cf, lo - (h, h, -h / 2), h), m) < 0; run = np.zeros(S.shape[:2]); sup = un = touch = 0; prev = S[:, :, 0]
    for q in range(1, m[2]):
        run = np.where(prev, 0, run + 1); x = S[:, :, q] & ~dilate(prev, 1 + q % 2, True)        # 1.5 pixels per layer on average: a little more than 45 degrees, hides the raster noise
        if x.any():
            un += x.sum(); sup += run[x].sum()
        prev = S[:, :, q]
    z0 = (v @ R[2]).min(); nz = n @ R[2]; cz = C @ R[2]; ov = (nz < -.72) & (cz > z0 + .4); front = ar[ov & (n[:, 1] < -.4)].sum(); foot = ar[(nz < -.99) & (cz < z0 + .15)].sum()
    fits = (np.sort(H[:2]) <= np.sort(BED[:2])).all() and H[2] <= BED[2]; tip = H[2] / max(foot, 1) ** .5; cost = 3 * sup * h ** 3 / V + 2 * ar[ov].sum() / ar.sum() + .5 * front / ar.sum() + .15 * H[2] / np.ptp(v, axis=0).max() + .05 * min(tip, 12) + 1.5 * abs(load_ @ R[2]) + 100 * (not fits)
    R_.append((cost, sup * h ** 3 / 1000, ar[ov].sum(), front, foot, *H, abs(load_ @ R[2]), d, R, lo, fits))
R_.sort(key=lambda r: r[0]); print('%d directions, voxel %.2f mm, part %.1f ml' % (len(U), h, V / 1000)); print(' no | space under overhangs ml | overhang mm2, of it front | flat on the plate mm2 | size on the plate | layers across load | this side goes down | cost')
for i, r in enumerate(R_[:8], 1): print('%3d | %7.1f | %7.0f %6.0f | %7.0f | %4.0f x %3.0f x %3.0f%s | %4.2f | %s | %.2f' % (i, r[1], r[2], r[3], r[4], r[5], r[6], r[7], '' if r[12] else ' TOO BIG', r[8], ' '.join('%5.2f' % x for x in r[9]), r[0]))
if R_[0][4] < 100: print('NOTE hardly any flat contact in the best direction: cut a flat base (split.py --type none) or use a brim')
if 'write' in o:
    for i, k in enumerate(floats(o, 'pick', 1)):
        if int(k) > len(R_): break
        r = R_[int(k) - 1]; w = o['write'] if not i else os.path.splitext(o['write'])[0] + '_%d.stl' % int(k); p = v @ r[10].T; c = np.array([(p[:, 0].min() + p[:, 0].max()) / 2, (p[:, 1].min() + p[:, 1].max()) / 2, p[:, 2].min()]); save(w, p - c, f, 'FDM print pose, mm'); json.dump(dict(R=r[10].tolist(), o=c.tolist()), open(os.path.splitext(w)[0] + '.pose.json', 'w')); print('wrote', w)
print('%.0fs' % (time.time() - T0))
