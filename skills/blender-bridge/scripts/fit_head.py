"""bend the anatomical base head so that it matches the marks read off one or more photos (thin plate spline with small bending)
  fit_head.py -- marks marks.png                              picture of the marks, names and places are printed
  fit_head.py -- fit photos.json out_prefix [--scale 6] [--subdiv 1] [--stiff 1] [--sym 1] [--depth 1]
  fit_head.py -- test                                         self-test with a known head
photos.json: {"photos": [{"size": [w, h], "fov": 30, "marks": {"eye_in.L": [x, y], "nose_tip": [x, y], ...}}, ...]}
  pixels from the top left corner; .L / .R = the PERSON'S left / right; leave out what is not visible; fov (degrees, longer side)
  only if known. The camera of every photo is solved, so photos from different places can be mixed.
out: <prefix>.npz (v, q in mm, eyeballs included and still round), <prefix>.json (cameras for rendering from the photo's place, errors)
A mark that is far off is reported: look at it in the photo again before raising the freedom. --stiff up = calmer surface.
One photo says nothing about depth: there the base head decides. Use a side view too if there is one.
"""
import bpy, os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import human_base as hb
from mlib import argv, options

MARKS = {k: np.array(p) for k, p in json.load(open(os.path.join(hb.DATA, 'head_marks.json'))).items()}
# places no photo shows: they keep the skull and the neck in shape
REST = np.array([(0, 21, 392), (0, -60, 339), (0, 86, 319), (0, 58, 219), (62, 18, 339), (-62, 18, 339), (50, -30, 324), (-50, -30, 324), (48, -12, 150), (-48, -12, 150), (0, -60, 130), (0, 60, 130)], float)
FOV = 28.                                              # guess when nothing is known: a portrait lens

def rodr(w):
    t = np.linalg.norm(w) + 1e-12; k = w / t; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K

def lm(f, p, n=40, mu=1e-2):
    r = f(p); c = r @ r
    for _ in range(n):
        J = np.stack([(f(p + e) - r) / 1e-4 for e in np.eye(len(p)) * 1e-4], 1); H = J.T @ J; g = J.T @ r; c0 = c
        for _ in range(8):
            d = np.linalg.solve(H + mu * np.diag(np.diag(H) + 1e-9), -g); r2 = f(p + d)
            if r2 @ r2 < c: p, r, c = p + d, r2, r2 @ r2; mu = max(mu / 5, 1e-9); break
            mu *= 5
        else: break
        if c0 - c < 1e-7 * c0: break
    return p, c

class Spline:
    """displacement field given at points C, bends as little as possible in between"""
    def __init__(s, C, soft=.5):
        n = len(C); s.C = C; s.n = n; K = -np.linalg.norm(C[:, None] - C[None], axis=2) + np.eye(n) * soft; P = np.c_[np.ones(n), C / 100]
        s.Li = np.linalg.inv(np.block([[K, P], [P.T, np.zeros((4, 4))]])); B = s.Li[:n, :n]; w, v = np.linalg.eigh((B + B.T) / 2); s.S = (v * np.sqrt(np.clip(w if w.sum() > 0 else -w, 0, None))).T
    def basis(s, X): return np.c_[-np.linalg.norm(X[:, None] - s.C[None], axis=2), np.ones(len(X)), X / 100] @ s.Li[:, :s.n]
    def warp(s, D, X):
        out = np.empty_like(X)
        for i in range(0, len(X), 20000): out[i:i + 20000] = X[i:i + 20000] + s.basis(X[i:i + 20000]) @ D
        return out

def look(p):
    """camera from 7 numbers: head turned by a rotation vector, then moved to (x, y, -distance), log of focal length / size"""
    return rodr(p[:3] + 1e-9), p[3:6] * 100, np.exp(p[6])
def project(p, X, size):
    R, t, f = look(p); q = X @ R.T + t; f *= max(size); return np.c_[size[0] / 2 + f * q[:, 0] / -q[:, 2], size[1] / 2 - f * q[:, 1] / -q[:, 2]]

def hidden(p, X):
    """share of the marks that would be on the far side of the head"""
    R, t, _ = look(p); o = X * (1, 1, 0) - (0, -30, 0); o /= np.linalg.norm(o, axis=1, keepdims=True) + 1e-9; d = -(X @ R.T + t); return float((((o @ R.T) * d).sum(1) < -.25 * np.linalg.norm(d, axis=1)).mean())

def solve_camera(X, uv, size, fov):
    f = .5 / np.tan(np.radians(fov or FOV) / 2); ctr = X.mean(0); spread = max(np.linalg.norm(uv - uv.mean(0), axis=1).max(), 1); best = None
    up = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]])     # head axes to camera axes when seen from the front
    for yaw in range(-150, 181, 30):
        a = np.radians(yaw); R = up @ np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); q = (X - ctr) @ R.T
        z = f * max(size) * max(np.linalg.norm(q[:, :2], axis=1).max(), 1) / spread; m = uv.mean(0)
        t = np.array([(m[0] - size[0] / 2) * z / (f * max(size)), -(m[1] - size[1] / 2) * z / (f * max(size)), -z]) - R @ ctr
        w = np.array(__import__('mathutils').Matrix(R.tolist()).to_quaternion().to_exponential_map()); p = np.r_[w, t / 100, np.log(f)]
        res = lambda y: np.r_[((project(np.r_[y, np.log(f)], X, size) - uv) / spread * 80).ravel(), np.maximum(0, (X @ look(np.r_[y, 0])[0].T + y[3:6] * 100)[:, 2] + 50)]
        try: y, c = lm(res, p[:6], 60)
        except np.linalg.LinAlgError: continue
        c = (c + 1e-3) * (1 + 8 * hidden(np.r_[y, 0], X))
        if best is None or c < best[1]: best = (np.r_[y, np.log(f)], c)
    if best is None: raise SystemExit('no camera found, check the marks')
    return best

def swap(k): return k[:-1] + ('R' if k[-1] == 'L' else 'L') if k[-2:] in ('.L', '.R') else k

def fit(photos, stiff=1., sym=1., depth=1., verbose=True):
    """photos as in the file; returns (spline, displacements, cameras, report)"""
    for i, h in enumerate(photos):
        bad = [k for k in h['marks'] if k not in MARKS]
        if bad: raise SystemExit('photo %d: unknown marks %s; known: %s' % (i, bad, ', '.join(MARKS)))
        if len(h['marks']) < 6: raise SystemExit('photo %d: at least 6 marks, better 12 or more' % i)
    names = sorted({k for h in photos for k in h['marks']}); names = sorted({x for k in names for x in (k, swap(k))}); C = np.r_[[MARKS[k] for k in names], REST]; n = len(names); N = len(C); at = {k: i for i, k in enumerate(names)}
    O = []; cam = []; warn = []
    for i, h in enumerate(photos):
        ks = list(h['marks']); uv = np.array([h['marks'][k] for k in ks], float); X = np.array([MARKS[k] for k in ks]); p, c = solve_camera(X, uv, h['size'], h.get('fov'))
        _, c2 = solve_camera(np.array([MARKS[swap(k)] for k in ks]), uv, h['size'], h.get('fov'))
        if c2 < .5 * c: warn.append('photo %d fits much better with left and right exchanged: mirrored picture, or .L/.R mixed up?' % i)
        R, t, f = look(p); mm = np.abs((X @ R.T + t)[:, 2]).mean() / (f * max(h['size'])); cam.append(p); O.append((np.array([at[k] for k in ks]), uv, h['size'], mm, .05 if h.get('fov') else .35))
    T = Spline(C); F = T.basis(C[:n]); P = len(photos); mir = np.array([at[swap(k)] for k in names]); f0 = [p[6] for p in cam]; fl = np.array([-1, 1, 1.]); x = np.r_[np.zeros(3 * N), np.concatenate(cam)]
    pos = np.array([C[i] for i in range(n)])
    def res(x, w=None, stiff=stiff):
        D = x[:3 * N].reshape(N, 3); Y = pos + F @ D; r = []
        for i, (idx, uv, size, mm, sf) in enumerate(O):
            p = x[3 * N + 7 * i:3 * N + 7 * i + 7]; e = (project(p, Y[idx], size) - uv) * mm / .8; r += [(e if w is None else e * w[i][:, None]).ravel(), [(p[6] - f0[i]) / sf]]
        r += [(T.S @ D * 1.2 * stiff).ravel(), (D[:n] / 25 * (1, depth, 1)).ravel(), (D[n:] / 4).ravel(), ((D[:n] - D[mir] * fl) / 3 * sym).ravel()]
        return np.concatenate(r)
    def errors(x): D = x[:3 * N].reshape(N, 3); Y = pos + F @ D; return [np.linalg.norm(project(x[3 * N + 7 * i:3 * N + 7 * i + 7], Y[o[0]], o[2]) - o[1], axis=1) * o[3] for i, o in enumerate(O)]
    y, _ = lm(lambda y: res(y, None, 6 * stiff + 6), x, 25); y, _ = lm(lambda z: res(z, [1 / np.maximum(1, a / 2.) for a in errors(y)], 6 * stiff + 6), y, 15); e = errors(y)     # stiff head: a wrong mark stands out
    far = [[i, k, round(float(b), 1)] for i, (h, a) in enumerate(zip(photos, e)) for k, b in zip(h['marks'], a) if b > max(5., 3.5 * np.median(a))]
    x, _ = lm(res, y, 25); e = errors(x); w = [1 / np.maximum(1, a / 2.) for a in e]; x, _ = lm(lambda y: res(y, w), x, 15); e = errors(x); D = x[:3 * N].reshape(N, 3)      # far-off marks count less
    rep = dict(rms_mm=[round(float(np.sqrt((a ** 2).mean())), 2) for a in e], far=far, moved_mm=round(float(np.linalg.norm(D, axis=1).max()), 1), warnings=warn)
    if verbose:
        print('FIT marks off by (mm, real size)', rep['rms_mm'], '| largest shift %.1f mm' % rep['moved_mm'])
        for i, k, b in rep['far']: print('FAR photo %d %s: %.1f mm away from what the other marks suggest, check it in the photo' % (i, k, b))
        for a in warn: print('WARNING', a)
    return T, D, [x[3 * N + 7 * i:3 * N + 7 * i + 7] for i in range(P)], rep

def bent(T, D, scale=1., subdiv=1, part='head'):
    """the warped head; eyeballs are moved and scaled but stay round"""
    ps = hb.pieces_of(part, subdiv=subdiv); out = []
    for k, (v, q) in ps.items():
        if k == 'skin': v = T.warp(D, v)
        else: c = ps['sclera.' + k[-1]][0]; c = (c.min(0) + c.max(0)) / 2; a = T.warp(D, np.r_[[c], c + np.eye(3) * 8]); v = (v - c) * np.linalg.norm(a[1:] - a[0], axis=1).mean() / 8 + a[0]
        out.append((v / scale, q))
    return hb.join(out)

def blender_camera(p, size, scale=1.):
    """location (mm) and rotation matrix of a Blender camera beside the fitted head, horizontal field of view in degrees"""
    R, t, f = look(p); return dict(location=(-R.T @ t / scale).round(4).tolist(), rotation=R.T.round(6).tolist(), fov_long_side=round(float(np.degrees(2 * np.arctan(.5 / f))), 3), size=list(size))

def test():
    """bends the base head by a known, smooth amount, photographs it from known places with 1 pixel of noise and fits it back"""
    g = np.random.default_rng(4); names = list(MARKS); C = np.array([MARKS[k] for k in names]); ctl = [k for k in ('eye_out.L', 'brow_mid.L', 'mouth.L', 'jaw_corner.L', 'lobe.L', 'ala.L', 'nose_tip', 'nasion', 'cupid', 'chin')]
    K = [MARKS[k] for k in ctl] + [MARKS[swap(k)] for k in ctl[:6]]; d = g.normal(0, 4., (len(ctl), 3)); d[6:, 0] = 0; D0 = np.r_[d, d[:6] * (-1, 1, 1), np.zeros((len(REST), 3))]; T0 = Spline(np.r_[K, REST], 3.)
    Y = T0.warp(D0, C); v = hb.load('head', subdiv=0, eyes=False)[0]; face = (v[:, 2] > 165) & (v[:, 2] < 310) & (v[:, 1] < -50); V1 = T0.warp(D0, v); up = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]])
    def shot(yaw, fov, size, known=False):
        f = .5 / np.tan(np.radians(fov) / 2); a = np.radians(-yaw); R = up @ rodr(np.array([.08, 0, 0])) @ np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        p = np.r_[np.array(__import__('mathutils').Matrix(R.tolist()).to_quaternion().to_exponential_map()), (-R @ (0, -50, 250) + (0, 0, -330 * f)) / 100, np.log(f)]; uv = project(p, Y, size) + g.normal(0, 1., (len(Y), 2))
        o = C * (1, 1, 0) - (0, -30, 0); vis = (o / np.linalg.norm(o, axis=1, keepdims=True) @ R.T)[:, 2] > .1
        return dict(size=size, marks={k: uv[i].tolist() for i, k in enumerate(names) if vis[i]}, **(dict(fov=fov) if known else {}))
    def off(A, B, axis=None):      # face only, after the best similarity; axis = leave out this direction
        a, b = A[face] - A[face].mean(0), B[face] - B[face].mean(0); U, s, W = np.linalg.svd(a.T @ b); R = U @ np.diag([1, 1, np.sign(np.linalg.det(U @ W))]) @ W; e = a @ R * ((b * (a @ R)).sum() / (a * a).sum()) - b
        if axis is not None: e = e - np.outer(e @ axis, axis)
        return float(np.sqrt((e ** 2).sum(1).mean()))
    ok = True; S = (1000, 1200); ax = np.array([np.sin(np.radians(35)), -np.cos(np.radians(35)), 0])
    for lab, ph, lim, axis in (('front + three-quarter + side', [shot(0, 30, S), shot(40, 25, S), shot(85, 30, S)], .45, None), ('one three-quarter photo, as seen from there', [shot(35, 30, S, True)], .5, ax), ('one three-quarter photo, whole shape', [shot(35, 30, S, True)], 1., None)):
        T, D, cam, rep = fit(ph); V = T.warp(D, v); e0, e1 = off(v, V1, axis), off(V, V1, axis); good = e1 < lim * e0 and max(rep['rms_mm']) < 1.5; ok &= good; print('TEST %-45s face off by %.2f mm before, %.2f mm after %s' % (lab, e0, e1, 'ok' if good else 'FAILED'))
    for yaw in (35, 10): m = shot(yaw, 30, S); m['marks'] = {swap(k): p for k, p in m['marks'].items()}; w = fit([m], verbose=False)[3]['warnings']; print('TEST left and right exchanged at %d degrees: %s' % (yaw, 'noticed ok' if w else 'NOT NOTICED')); ok &= bool(w)
    w = fit([shot(35, 30, S)], verbose=False)[3]['warnings']; print('TEST correct sides: %s' % ('WRONG ALARM' if w else 'no alarm, ok')); ok &= not w
    m = shot(0, 30, S); m['marks']['mouth.L'][1] += 60; fr = fit([m], verbose=False)[3]['far']; print('TEST misplaced mark', 'reported ok' if any(x[1] == 'mouth.L' for x in fr) else 'NOT REPORTED', fr); ok &= any(x[1] == 'mouth.L' for x in fr)
    if not ok: raise SystemExit('PROBLEM: self-test failed')

if __name__ == '__main__':
    a, o = options(argv(), scale=1., subdiv=1, stiff=1., sym=1., depth=1.); cmd = a[0] if a else ''
    if cmd == 'test': test()
    elif cmd == 'marks':
        v, q = hb.load('head', subdiv=1); keep = v[:, 2] > 150; q = q[keep[q].all(1)]; i = np.unique(q); r = np.zeros(len(v), int); r[i] = np.arange(len(i)); v, q = v[i], r[q]
        b, bq = hb.load('eye'); b = b / 34 * 5; ps = [(v, q)]; ks = [k for k in MARKS if not k.endswith('.R')]; ps += [(b + MARKS[k], bq) for k in ks]
        hb.sheet(a[1], [('marks', *hb.join(ps))], 1100, ((0, 'front'), (90, 'side'))); print('MARKS', ', '.join('%s %s' % (k, MARKS[k].round().astype(int).tolist()) for k in ks))
    elif cmd == 'fit':
        ph = json.load(open(a[1], encoding='utf8'))['photos']; T, D, cam, rep = fit(ph, o['stiff'], o['sym'], o['depth']); v, q = bent(T, D, o['scale'], o['subdiv']); hb.save(a[2] + '.npz', v, q)
        rep['cameras'] = [blender_camera(p, h['size'], o['scale']) for p, h in zip(cam, ph)]; json.dump(rep, open(a[2] + '.json', 'w'), indent=1); print('HEAD %s.npz %.1f x %.1f x %.1f mm' % (a[2], *np.ptp(v, 0)))
    else: raise SystemExit('marks, fit or test')
