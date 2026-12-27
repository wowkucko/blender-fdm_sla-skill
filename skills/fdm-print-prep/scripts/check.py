"""FDM printability of a part in its print pose (z=0 on the plate).   -- print.stl [--px .3] [--bridge 10] [--line .42] [--json out.json]
Closed mesh, build volume, contact with the plate, islands, overhangs beyond about 50 degrees from vertical, bridges, thin walls, thin upright columns.
Exit code 1 only for a broken mesh, a part that does not fit or walls that cannot be printed; overhangs are listed, not judged."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flib import *; from mathutils import Vector
A_, O = args(); T0 = time.time(); P, F = load(A_[0]); size = np.ptp(P, axis=0); P = P - (0, 0, P[:, 2].min()); LINE = float(O.get('line', LINE)); BR = float(O.get('bridge', 10)); px = float(O.get('px', max(.3, size.max() / 600))); bad = []; rep = {}
print('== %s  size %s mm, %.1f ml, %d triangles' % (os.path.basename(A_[0]), size.round(1), volume(P, F), len(F))); s = soundness(P, F); print('shells %d | open edges %d | edges with >2 faces %d | wrongly turned %d' % s)
if s[1] or s[2] or s[3]: bad.append('mesh is not closed')
if (np.sort(size[:2]) > np.sort(BED[:2])).any() or size[2] > BED[2]: bad.append('does not fit into %.0f x %.0f x %.0f mm' % BED)
# layers; m layers back and m+1 pixels sideways = 51 degrees from vertical, enough to swallow raster noise at exactly 45
m = 4; lo = P.min(0) - 3 * px; lo[2] = px / 2; n = np.ceil((P.max(0) - lo) / px).astype(int) + 4; g = level(P, F, lo, px); hist = []; top = np.zeros(n[:2]); fl_prev = np.zeros(n[:2], bool); pts = []; isl = []; bridges = []; cols = []; vol = 0.
def spans(open_, base):
    """shortest anchored bridge through every pixel of open_, in 4 directions (pixels; inf = no two ends)"""
    best = np.full(open_.shape, np.inf); X, Y = open_.shape; i = np.arange(X)[:, None]; j = np.arange(Y)[None]
    for k, f in ((0, 1.), (1, 1.), (2, 2 ** .5), (3, 2 ** .5)):
        if k == 0: a, b = open_, base; back = lambda z: z
        elif k == 1: a, b = open_.T, base.T; back = lambda z: z.T
        else:
            jj = (j + i) if k == 2 else (j - i + X - 1); a = np.zeros((X, X + Y), bool); b = a.copy(); a[i, jj] = open_; b[i, jj] = base; a, b = a.T, b.T; back = lambda z, jj=jj: z.T[i, jj]      # along the sheared columns = diagonals
        w = np.arange(a.shape[1])[None] * np.ones((a.shape[0], 1), int); L = np.maximum.accumulate(np.where(a, -1, w), 1); Rr = np.minimum.accumulate(np.where(a, 10 ** 6, w)[:, ::-1], 1)[:, ::-1]; good = a & (L >= 0) & (Rr < 10 ** 6); r = np.arange(a.shape[0])[:, None]; good &= b[r, np.clip(L, 0, None)] & b[r, np.clip(Rr, 0, a.shape[1] - 1)]; best = np.minimum(best, back(np.where(good, (Rr - L - 1) * f, np.inf)))
    return best
step = max(1, round(1. / px))
for k0 in range(0, n[2], 48):
    q = min(48, n[2] - k0); S_ = dense(g, (n[0], n[1], q), (0, 0, k0)) < 0
    for i in range(q):
        k = k0 + i; S = S_[:, :, i]; z = lo[2] + k * px
        if not k: first = S.copy()
        if k and S.any():
            pv = hist[-1]; back = hist[0]; M = len(hist)
            if k % step == 0:                              # thin upright columns
                L, c = label(S); a = np.bincount(L[S], minlength=c) * px * px
                for t in np.nonzero(a < 12.6)[0]: x = np.argwhere(L == t).mean(0) * px + lo[:2]; cols.append((*x, z, a[t]))
            new = S & ~pv
            if new.any():
                L = S & dilate(pv, 1)                      # islands: pieces of this layer that touch nothing below
                while True:
                    K = dilate(L, 3) & S
                    if (K == L).all(): break
                    L = K
                U = S & ~L; fl = (S & ~dilate(back, M + 1, True) & ~pv) | U
                if U.any():
                    lb, c = label(U)
                    for t in range(c): w = np.argwhere(lb == t); isl.append((*(w.mean(0) * px + lo[:2]), z, len(w) * px * px))
                if fl.any():
                    x0, y0 = np.maximum(np.argwhere(fl).min(0) - int(1.5 * BR / px), 0); x1, y1 = np.argwhere(fl).max(0) + int(1.5 * BR / px) + 1; w = (slice(x0, x1), slice(y0, y1)); b = spans(new[w], pv[w]) * px; e = np.zeros_like(fl); e[w] = (b <= BR) & fl[w] & ~U[w]
                    if e.any(): bl = np.zeros(fl.shape); bl[w] = np.where(np.isfinite(b), b, 0); j = np.argwhere(e); j = j[bl[e] > 3.5]; bridges += [(*(x * px + lo[:2]), z, bl[tuple(x)]) for x in j[::max(1, len(j) // 40)]]
                    fl = fl & ~e; j = fl & ~fl_prev
                    if j.any(): w = np.argwhere(j); vol += (z - top[j]).sum() * px * px; pts.append(np.c_[w * px + lo[:2], np.full(len(w), z), (top[j] > 0)])
                fl_prev = fl
            else: fl_prev = np.zeros_like(S)
        top[S] = z; hist = (hist + [S])[-m:]
# plate
a = first.sum() * px * px; L, c = label(first); foot = np.sqrt(a); print('plate contact %.0f mm2 in %d place(s), height / contact width = %.1f' % (a, c, size[2] / max(foot, .1)), '-> use a brim or widen the base' if size[2] > 5 * foot or a < 60 else '')
# overhangs
Q = np.concatenate(pts) if pts else np.empty((0, 4)); tot = len(Q) * px * px; print('needs support: %.0f mm2 of undersides (%.0f %% of it above the part itself), empty space below them %.1f ml' % (tot, 100 * Q[:, 3].mean() if len(Q) else 0, vol / 1000)); rep.update(overhang_mm2=tot, under_ml=vol / 1000)
if len(Q):
    G = groups(Q[:, :3], 3 * px if 3 * px > 1.5 else 1.5); w = np.bincount(G) * px * px
    for t in np.argsort(w)[::-1][:10]:
        if w[t] < 1.5: break
        r = Q[G == t]; print('   %7.1f mm2 at x %.0f..%.0f  y %.0f..%.0f  z %.1f..%.1f' % (w[t], r[:, 0].min(), r[:, 0].max(), r[:, 1].min(), r[:, 1].max(), r[:, 2].min(), r[:, 2].max()))
isl = sorted((x for x in isl if x[3] > .15), key=lambda x: -x[3]); print('islands (start in mid-air): %d' % len(isl), ' '.join('(%.0f %.0f %.1f: %.1f mm2)' % x for x in isl[:8])); rep['islands'] = len(isl)
if bridges: b = np.array(bridges); t = b[b[:, 3].argmax()]; print('bridges up to %.0f mm print without support; longest %.1f mm at %.0f %.0f %.1f%s' % (BR, t[3], *t[:3], ' (over 5 mm: expect some sag)' if t[3] > 5 else '')); rep['bridge_mm'] = float(t[3])
# walls
T = bvh(P, F); A = P[F]; w = np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1); rg = np.random.default_rng(1); j = rg.choice(len(F), 20000, p=w / w.sum()); bc = rg.dirichlet((1, 1, 1), len(j)); q = (A[j] * bc[:, :, None]).sum(1); u = np.cross(A[j, 1] - A[j, 0], A[j, 2] - A[j, 0]); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-12
def ray(x, y):                                             # only walls with roughly parallel sides; the tip of a wedge is not a wall
    h = T.ray_cast(Vector(x), Vector(y)); return h[3] + .01 if h[3] is not None and h[1].dot(Vector(y)) > .75 else 99.
t = np.array([ray(x, y) for x, y in zip((q - u * .01).tolist(), (-u).tolist())]); side = np.abs(u[:, 2]) < .7; lim = [LINE, 2 * LINE, 1.2]; sh = [100 * ((t < x) & side).mean() for x in lim]; print('walls: thinner than one line (%.2f mm) %.2f %%, two lines (%.2f) %.2f %%, 1.2 mm %.2f %% of the surface' % (lim[0], sh[0], lim[1], sh[1], sh[2])); rep['wall_under_two_lines_pct'] = sh[1]
r = q[(t < lim[1]) & side]
if len(r):
    G = groups(r, 3.); c = np.bincount(G)
    for i in np.argsort(c)[::-1][:6]: print('   thin near %s, about %.0f mm2' % (r[G == i].mean(0).round(0).astype(int).tolist(), c[i] / len(j) * w.sum() / 2))
if sh[0] > .3: bad.append('%.1f %% of the surface belongs to walls thinner than one line: they will be missing from the print' % sh[0])
if cols:
    C = np.array(cols); G = groups(C[:, :3], 1.6); out = []
    for i in range(G.max() + 1):
        r = C[G == i]; H = np.ptp(r[:, 2]) + 1
        if H >= 4: out.append((H, 2 * np.sqrt(np.median(r[:, 3]) / np.pi), *r[r[:, 2].argmin(), :3]))
    out.sort(reverse=True); print('thin upright columns (under 4 mm across, 4 mm or taller): %d' % len(out), ' '.join('(%.0f mm tall, %.1f mm thick, from %.0f %.0f %.0f)' % x for x in out[:6])); rep['columns'] = len(out)
rep['problems'] = bad
if 'json' in O: json.dump(rep, open(O['json'], 'w'))
print('PROBLEM ' + '; '.join(bad) if bad else 'NO BLOCKING FAULT (read the overhang, island and wall lines above)', '| %.0fs' % (time.time() - T0)); sys.exit(1 if bad else 0)
