"""Shared helpers of the FDM scripts. Millimetres, z up, front = -Y. The STL and voxel helpers come from the resin skill's rlib.py."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'resin-print-prep', 'scripts'))      # no '..': Windows paths end at 260 characters
from rlib import *          # args, load, save, volume, edges, level, dense, bvh, tree, np, f32, json, time

BED = (256., 256., 250.)    # Bambu Lab P1P; the front left 18 x 28 mm corner is not printable
LINE = .42                  # line width of the 0.4 mm nozzle in the Bambu profiles


def floats(o, k, d):
    v = o.get(k, d)
    return [float(x) for x in (v if isinstance(v, (list, tuple)) else [v])]


def need_solid(v, f, name):
    s = soundness(v, f)
    if s[1] or s[2] or s[3]:
        raise SystemExit('PROBLEM %s is not a clean closed volume (open %d, multi %d, turned %d): repair it first' % (name, *s[1:]))
    if volume(v, f) <= 0: raise SystemExit('PROBLEM %s is inside out' % name)
    return s[0]


def dilate(a, k=1, diag=False):
    for i in range(k):
        b = a.copy(); b[1:] |= a[:-1]; b[:-1] |= a[1:]
        c = b if (diag and i % 2) else a                  # every second step also diagonally: grows as an octagon, not a diamond
        b = b.copy(); b[:, 1:] |= c[:, :-1]; b[:, :-1] |= c[:, 1:]; a = b
    return a


# ---- solids and exact Booleans (bpy) ----
def prism(poly, z0, z1, poly1=None):
    """closed prism or frustum from an anticlockwise convex outline (n,2); poly1 = outline at z1"""
    a = np.asarray(poly, float); b = a if poly1 is None else np.asarray(poly1, float); n = len(a); i = np.arange(n); j = (i + 1) % n
    v = np.r_[np.c_[a, np.full(n, z0)], np.c_[b, np.full(n, z1)]]; k = np.arange(1, n - 1)
    return v, np.r_[np.c_[i, j, j + n], np.c_[i, j + n, i + n], np.c_[0 * k, k + 1, k], np.c_[0 * k + n, k + n, k + 1 + n]].astype(np.int32)


def stack(rings):
    """closed solid from [(outline (n,2), z), ...], bottom to top, all outlines with the same number of points"""
    n = len(rings[0][0]); v = np.concatenate([np.c_[r, np.full(n, z)] for r, z in rings]); i = np.arange(n); j = (i + 1) % n; k = np.arange(1, n - 1); t = (len(rings) - 1) * n
    f = [np.c_[0 * k, k + 1, k], np.c_[0 * k + t, k + t, k + 1 + t]]
    for m in range(len(rings) - 1): a = m * n; f += [np.c_[i + a, j + a, j + a + n], np.c_[i + a, j + a + n, i + a + n]]
    return v, np.concatenate(f).astype(np.int32)


def ngon(across, n=8, at=(0, 0)):
    """regular outline by its width across flats, one flat facing down (-y)"""
    t = 2 * np.pi * (np.arange(n) + .5) / n - np.pi / 2; r = across / 2 / np.cos(np.pi / n)
    return np.c_[np.cos(t), np.sin(t)] * r + at


def coarse(v, f, h):
    """the same closed surface with its vertices snapped to a grid of size h: far fewer triangles for voxel work at 2 h and above"""
    q = np.round(v / h).astype(np.int64); q -= q.min(0); n = q.max(0) + 1; u, j = np.unique((q[:, 0] * n[1] + q[:, 1]) * n[2] + q[:, 2], return_inverse=True); j = j.ravel(); g = j[f]; g = g[(g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 0] != g[:, 2])]
    c = np.bincount(j); return np.stack([np.bincount(j, v[:, k]) / c for k in range(3)], 1), g.astype(np.int32)


def join(ms):
    v, f, n = [], [], 0
    for a, b in ms: v.append(a); f.append(np.asarray(b) + n); n += len(a)
    return np.concatenate(v), np.concatenate(f)
