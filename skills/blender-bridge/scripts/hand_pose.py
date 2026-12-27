"""bend the anatomical hand on to given joints: joints in, skinned hand with nails and creases out (mm)
background:  hand_pose.py -- demo hands.png                      (rest, relaxed, grip, fist, point; look at it first)
             hand_pose.py -- pose joints.json out.npz [--side L] [--subdiv 3] [--detail 1]
joints.json / dict: forearm, wrist, index, middle, ring, little = [knuckle, middle joint, end joint, tip], thumb = [knuckle, joint, tip]
in a script: import hand_pose as hp
             J = hp.bend(hp.GRIP, side='L', scale=6)             joints from angles, in the frame of human_base 'hand'; hp.clash(J) = fingers in each other
             J = hp.place(J, wrist, fingers, back)               moved to a wrist point, finger direction, direction the back of the hand faces
             J['forearm'] = [x, y, z]                            any joint may be moved by hand afterwards
             v, q = hp.pose(J)                                   J['side'] = 'R' / 'L'; thickness follows the length of the palm
Skin moves along curved bone chains with harmonic weights, no rigid segments. Finger joints lie in the MIDDLE of the finger:
to hold a bar put them one finger radius (hp.radius(scale), about 6 mm in real size) plus the bar radius from its axis.
"""
import bpy, os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import human_base as hb
from mlib import argv, options

F4 = ('index', 'middle', 'ring', 'little'); F5 = F4 + ('thumb',)
# degrees: fingers = bend at knuckle, middle joint, end joint, spread to the thumb side; thumb = across the palm, bend at knuckle, bend at joint
RELAX = dict(index=(18, 28, 14, -8), middle=(24, 34, 18, 0), ring=(28, 38, 20, 5), little=(30, 38, 20, 12), thumb=(18, 8, 14))
GRIP = dict(index=(52, 68, 30, -8), middle=(56, 72, 32, 0), ring=(60, 72, 32, 5), little=(64, 68, 30, 12), thumb=(24, 0, 30))
FIST = dict(index=(78, 98, 52, -8), middle=(82, 100, 55, 0), ring=(84, 100, 55, 5), little=(86, 96, 52, 12), thumb=(6, 0, 60))
POINT = dict(FIST, index=(6, 6, 4, -4))

nrm = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)
def rot(axis, deg):
    k = nrm(np.asarray(axis, float)); a = np.radians(deg); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K

def _rig(side):
    z = np.load(os.path.join(hb.DATA, 'hand_rig.npz')); m = np.array([1, 1, 1.]) if side == 'R' else np.array([-1, 1, 1.])
    return {k: z[k].astype(float) * m for k in F5}, z['weights'] / 255., m

def radius(scale=1.): return 6. / scale

def rest(side='R', scale=1.):
    C, _, _ = _rig(side); J = {k: C[k][2:] / scale for k in F5}
    J['wrist'] = np.mean([C[k][1] for k in F4], 0) / scale; J['forearm'] = np.mean([C[k][0] for k in F4], 0) / scale; J['side'] = side; return J

def palm(J):
    """columns: along the fingers, from forefinger to little finger, direction the back of the hand faces"""
    a = nrm(np.mean([J[k][0] for k in F4], 0) - J['wrist']); l = np.asarray(J['little'][0]) - J['index'][0]; l = nrm(l - a * (l @ a))
    return np.stack([a, l, np.cross(l, a) * (1 if J['side'] == 'R' else -1)], 1)

def bend(angles, side='R', scale=1.):
    """joints from angles, see RELAX, GRIP"""
    J = rest(side, scale); a, l, b = palm(J).T
    def chain(P, M, ax, deg, i0):
        Q = [P[0]]
        for i, w in enumerate(deg): M = rot(M @ ax, w) @ M; Q.append(Q[-1] + M @ (P[i + i0 + 1] - P[i + i0]))
        return Q
    for k in F4:
        if k in angles: w = angles[k]; J[k] = np.array(chain(J[k], rot(np.cross(a, -l), w[3] if len(w) > 3 else 0), nrm(np.cross(J[k][1] - J[k][0], -b)), w[:3], 0))
    if 'thumb' in angles:
        w = angles['thumb']; P = J['thumb']; root = J['wrist'] + (P[0] - J['wrist']) * .35; M = rot(np.cross(-l, -b), w[0]); ax = nrm(np.cross(P[1] - P[0], J['little'][0] - P[0]))
        P = np.array([root + M @ (P[0] - root), *P[1:]]); d = np.diff(J['thumb'], axis=0); Q = [P[0]]
        for i in (0, 1): M = rot(M @ ax, w[i + 1]) @ M; Q.append(Q[-1] + M @ d[i])
        J['thumb'] = np.array(Q)
    return J

def place(J, wrist, fingers, back):
    """rigid move: wrist point, direction from wrist to knuckles, direction the back of the hand faces"""
    a = nrm(np.asarray(fingers, float)); b = np.asarray(back, float); b = nrm(b - a * (a @ b)); l = np.cross(a, b) * (1 if J['side'] == 'R' else -1)
    M = np.stack([a, l, b], 1) @ palm(J).T; return {k: p if k == 'side' else (np.asarray(p, float) - J['wrist']) @ M.T + np.asarray(wrist, float) for k, p in J.items()}

def _curve(J, h=.30, n=48):
    """polyline with rounded corners, same parameter for rest and target; whole numbers = joints"""
    J = np.asarray(J, float); m = len(J) - 1; s = np.linspace(0, m, m * n + 1); out = []
    for t in s:
        j = int(round(t))
        if 0 < j < m and abs(t - j) < h: a = J[j] + (J[j - 1] - J[j]) * h; b = J[j] + (J[j + 1] - J[j]) * h; u = (t - j + h) / (2 * h); out.append(a * (1 - u) ** 2 + J[j] * 2 * u * (1 - u) + b * u * u)
        else: i = min(int(t), m - 1); out.append(J[i] + (J[i + 1] - J[i]) * (t - i))
    return s, np.array(out)

def _frames(C, side):
    """tangent, sideways, dorsal along a curve; side = sideways direction (one, or one per point)"""
    T = nrm(np.gradient(C, axis=0)); L = np.broadcast_to(side, C.shape); L = nrm(L - T * (L * T).sum(1)[:, None]); return T, L, np.cross(L, T)

def _turn(a, b, x):
    """x turned by the smallest rotation that takes direction a to b, row by row"""
    c = np.cross(a, b); d = (a * b).sum(1)[:, None]; return x * d + np.cross(c, x) + c * (c * x).sum(1)[:, None] / np.maximum(1 + d, 1e-3)

def _edges(q):
    return np.unique(np.sort(np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]), 1), axis=0)

def _mean(x, E, n):
    dg = np.bincount(E.ravel(), minlength=n)[:, None]; return np.stack([np.bincount(E[:, 0], x[E[:, 1], a], n) + np.bincount(E[:, 1], x[E[:, 0], a], n) for a in range(x.shape[1])], 1) / dg

def pose(J, side=None, subdiv=3, thickness=1., detail=1., thumb_roll=0.):
    """skinned hand (v, q). thickness = factor or {finger: factor}; detail 0 = without nail edges and creases;
    thumb_roll turns the thumb nail about the thumb (degrees)"""
    J = {k: p if k == 'side' else np.asarray(p, float) for k, p in J.items()}; J['side'] = side = side or J.get('side', 'R'); sg = 1 if side == 'R' else -1
    for k, n in dict(index=4, middle=4, ring=4, little=4, thumb=3).items():
        if J[k].shape != (n, 3): raise SystemExit('%s needs %d joints' % (k, n))
    C0, W, _ = _rig(side); R0 = rest(side); A0, A1 = palm(R0), palm(J); Rp = A1 @ A0.T
    s = np.linalg.norm(np.mean([J[k][0] for k in F4], 0) - J['wrist']) / np.linalg.norm(np.mean([R0[k][0] for k in F4], 0) - R0['wrist'])
    wide = np.linalg.norm(J['little'][0] - J['index'][0]) / np.linalg.norm(R0['little'][0] - R0['index'][0])
    curl = [(np.cross(nrm(J[k][2] - J[k][1]), nrm(J[k][3] - J[k][2])) @ np.cross(nrm(J[k][1] - J[k][0]), -A1[:, 2])) for k in F4]
    if min(curl) < -.15: print('WARNING: a finger bends towards the back of the hand - wrong side, or joints in the wrong order?')
    p = hb.pieces_of('hand', side=side, level=1)['skin']; V, Q = hb.subdivide(*p, subdiv); w = np.concatenate([hb.subdivide(W[:, a], p[1], subdiv)[0] for a in ([0, 1, 2], [3, 4, 4])], 1)[:, :5]
    w = np.clip(w, 0, 1); w /= w.sum(1)[:, None]; n = len(V); out = np.zeros((n, 3)); lines = np.zeros(n)
    for i, k in enumerate(F5):
        c0 = C0[k]; f = s * (thickness.get(k, 1.) if isinstance(thickness, dict) else thickness); arm = nrm(J['forearm'] - J['wrist'])
        w1 = J['wrist'] + Rp @ (c0[1] - R0['wrist']) * s; c1 = np.concatenate([[w1 + arm * np.linalg.norm(c0[0] - c0[1]) * s, w1], J[k]])
        t, a = _curve(c0); _, b = _curve(c1); T0, T1 = nrm(np.gradient(a, axis=0)), nrm(np.gradient(b, axis=0))
        if k == 'thumb':
            N = np.broadcast_to(nrm(np.array([.72 * sg, -.65, .2])), a.shape); T0, L0, N0 = _frames(a, np.cross(T0, N) * sg)
            L1 = _turn(nrm(T0 @ Rp.T), T1, L0 @ Rp.T); r = np.radians(np.interp(t, [1, 2], [0, thumb_roll]))[:, None] * sg; L1 = L1 * np.cos(r) + np.cross(T1, L1) * np.sin(r); T1, L1, N1 = _frames(b, L1)
        else: T0, L0, N0 = _frames(a, A0[:, 1]); T1, L1, N1 = _frames(b, A1[:, 1])
        N0, N1 = N0 * sg, N1 * sg                            # now pointing to the back of the hand on both sides
        near = np.zeros(n, int); best = np.full(n, 1e18)
        for j in range(len(a)): d = ((V - a[j]) ** 2).sum(1); m = d < best; best[m] = d[m]; near[m] = j
        o = V - a[near]; e, l, h = ((o * X[near]).sum(1) for X in (T0, L0, N0)); u = t[near]
        kn = [0, 1, 1.6, 2.15, 9] if k != 'thumb' else [0, 1, 1.7, 2.2, 9]
        out += w[:, i:i + 1] * (b[near] + T1[near] * (e * f)[:, None] + L1[near] * (l * np.interp(u, kn, [s, s, wide, f, f]))[:, None] + N1[near] * (h * np.interp(u, kn, [s, s, s, f, f]))[:, None])
        if detail: lines += np.clip(w[:, i] * 4 - 3, 0, 1) * _lines(V, c0, w[:, i] > .9, l, h, u, k == 'thumb')
    E = _edges(Q); soft = np.interp(V[:, 2], [-127.6, -113.6], [.10, .5])[:, None]
    for _ in range(max(1, int(14 * 4. ** (subdiv - 2)))): out += (_mean(out, E, n) - out) * soft
    fold = np.clip(4 * w[:, 4] * (1 - w[:, 4]) * 1.6, 0, 1)[:, None] * .5       # the web of an opposed thumb needs more
    for _ in range(int(40 * 4. ** (subdiv - 2))): out += (_mean(out, E, n) - out) * fold
    if detail:
        nn = np.cross(out[Q[:, 2]] - out[Q[:, 0]], out[Q[:, 3]] - out[Q[:, 1]]); N = np.zeros((n, 3))
        for a in range(4): np.add.at(N, Q[:, a], nn)
        out += nrm(N) * (lines * detail * s)[:, None]
    return out, Q

def _lines(V, c, own, l, h, u, thumb):
    """height of nail edge and creases in mm of the real-size hand: narrow grooves, deep enough to survive 1:6"""
    G = lambda x, sig: np.exp(-(x / sig) ** 2); H = np.zeros(len(V)); m = len(c) - 1; k = own & (u > m - .9) & (u < m - .3)
    r = np.percentile(np.abs(l[k]), 90) if k.sum() > 20 else 7.; t = nrm(c[m] - c[m - 1]); x = (c[m] - V) @ t; back, front = np.clip(h / (.4 * r), 0, 1), np.clip(-h / (.4 * r), 0, 1)
    # nail: rounded rectangle on the back of the last bone, measured from the tip
    d = ((np.abs((x - 1.12 * r) / (.86 * r)) ** 3 + np.abs(l / (.70 * r)) ** 3) + 1e-9) ** (1 / 3.) - 1; d *= .78 * r; on = back * (u > m - 1.2) * (np.abs(l) < r)
    H += on * (-.80 * G(d - .30, .60) + .34 * (1 / (1 + np.exp(np.clip(d + .9, -9, 9) * 4))))
    for j, dep in ([(m - 2, 1.), (m - 1, .7)] if not thumb else [(m - 1, .9)]):
        y = (V - c[j]) @ nrm(nrm(c[j + 1] - c[j]) + nrm(c[j] - c[j - 1])); g = np.abs(u - j) < .55; side = np.clip(1.45 - np.abs(l) / (.75 * r), 0, 1)
        for q in (-1, 0, 1): H -= dep * (.36 if q else .46) * g * back * side * G(y - q * .30 * r - .35 * np.sin(l * .8 + q * 2), .50)
        H -= dep * .34 * g * front * side * G(y - .2 * np.sin(l * .5), .6)
    if not thumb: y = (V - c[2]) @ nrm(c[3] - c[2]); H -= .30 * (np.abs(u - 2.45) < .4) * front * np.clip(1.25 - np.abs(l) / (.8 * r), 0, 1) * G(y - .50 * np.linalg.norm(c[3] - c[2]), .6)
    return H

def clash(J, **kw):
    """[(finger, finger, crossing faces)]: fingers that run into each other; [] = free"""
    from mathutils.bvhtree import BVHTree
    v, q = pose(J, subdiv=1, detail=0, **kw); W = _rig('R')[1]; p = hb.pieces_of('hand', level=1)['skin'][1]
    w = np.concatenate([hb.subdivide(W[:, a], p, 1)[0] for a in ([0, 1, 2], [3, 4, 4])], 1)[:, :5]; own = np.where(w.max(1) > .8, w.argmax(1), -1); out = []
    T = [BVHTree.FromPolygons(v.tolist(), q[(own[q] == i).all(1)].tolist()) for i in range(5)]
    for i in range(5):
        for j in range(i): n = len(T[i].overlap(T[j])); out += [(F5[j], F5[i], n)] if n else []
    return out

if __name__ == '__main__':
    a, o = options(argv(), side='', subdiv=3, detail=1., cell=420); cmd = a[0] if a else ''
    if cmd == 'demo':
        P = [(n, *pose(J, subdiv=o['subdiv'], detail=o['detail'])) for n, J in (('rest', rest(o['side'] or 'R')),) + tuple((n, bend(x, o['side'] or 'R')) for n, x in dict(relaxed=RELAX, grip=GRIP, fist=FIST, point=POINT).items())]
        hb.sheet(a[1], P, o['cell'], ((0, 'back'), (90, 'side'), (180, 'palm'))); print('SHEET', a[1], '| fingers in each other:', {n: clash(bend(x, o['side'] or 'R')) for n, x in dict(relaxed=RELAX, grip=GRIP, fist=FIST, point=POINT).items()})
    elif cmd == 'pose':
        J = json.load(open(a[1], encoding='utf8')); J['side'] = o['side'] or J.get('side', 'R'); v, q = pose(J, subdiv=o['subdiv'], detail=o['detail']); hb.save(a[2], v, q); c = clash(J); print('CLASH', c) if c else None; print('HAND %s  %.1f x %.1f x %.1f mm' % (a[2], *np.ptp(v, 0)))
    else: raise SystemExit('demo or pose')
