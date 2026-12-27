"""Muscles and bones of the Z-Anatomy atlas as a reference for figures. The first call reads the big file (about a minute) and keeps a small copy.
-- --find deltoid                              names of the parts
-- --near x y z [--height 75]                  which muscles lie at this point of a figure that is 75 mm tall (feet at z 0, front = -y)
-- --export ref.npz --names deltoid "biceps brachii" [--side l] [--height 75]      chosen parts, scaled (.stl, .obj, .npz)
-- --export all.npz --system muscles|bones|both --height 75                      whole figure
-- --picture p.png [--names ...] [--focus x y z size] [--views 0 90 180]              names are coloured red, everything else grey; views: 0 front, 90 its left side, 180 back
The atlas stands upright with arms hanging. Use it to learn where a muscle starts, ends and bulges, and to measure; pose and build the figure yourself.
Licence: CC BY-SA 4.0 (Z-Anatomy, based on BodyParts3D), some parts non-commercial. Do not put its meshes into a model that is sold or shared without checking this."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tlib import *; import re
pos, o = args(find='', near=[0.], export='', names=[], side='', system='muscles', height=1705., picture='', focus=[0.], views=[0., 90., 180.])
C = os.path.join(HOME, 'zanatomy', 'muscles_bones.npz')
if not os.path.exists(C):
    bpy.ops.wm.open_mainfile(filepath=tool('zanatomy', 'Z-Anatomy', 'Startup.blend'), use_scripts=False, load_ui=False); V, F, N, K, S = [], [], [], [], [0]; b = 0; seen = set()
    for c, kind in (('1: Skeletal system', 1), ('4: Muscular system', 0)):
        for x in bpy.data.collections[c].all_objects:
            if x.type != 'MESH' or not x.data.polygons or x.name.endswith('.g') or x.name in seen: continue
            if not re.search(r'\.[lr]$', x.name) and '.' in x.name: continue
            v, f = tris(x.data); M = np.array(x.matrix_world); v = v @ M[:3, :3].T + M[:3, 3]
            if np.abs(v[:, 0]).max() > .6: continue      # spare parts lying beside the body
            seen.add(x.name); f = f[:, ::-1] if np.linalg.det(M[:3, :3]) < 0 else f; V.append(v); F.append(f + b); b += len(v); N.append(x.name); K.append(kind); S.append(S[-1] + len(f))
    np.savez(C, v=np.vstack(V).astype(np.float32), f=np.vstack(F).astype(np.int32), names=np.array(N), kind=np.array(K), start=np.array(S)); print('small copy written: %d parts' % len(N))
d = np.load(C); N = d['names'].tolist(); K = d['kind']; S = d['start']; V = d['v'].astype(float) * 1000; F = d['f']; z0 = V[:, 2].min(); k = o['height'] / (V[:, 2].max() - z0); V = (V - (0, 0, z0)) * k
def pick(words): return [i for i, n in enumerate(N) if (not o['side'] or n.endswith('.' + o['side']) or '.' not in n) and any(w.lower() in n.lower() for w in words)]
def part(ids):
    f = np.concatenate([F[S[i]:S[i + 1]] for i in ids]); u, j = np.unique(f, return_inverse=True); return V[u], j.reshape(-1, 3)
print('atlas: %d muscles and tendons, %d bones; figure height %.1f mm' % ((K == 0).sum(), (K == 1).sum(), o['height']))
if o['find']:
    r = pick([o['find']])
    for i in r[:60]: v, _ = part([i]); print('  %-55s z %.1f to %.1f mm, x %.1f to %.1f, y %.1f to %.1f' % (N[i], *v[:, 2][[v[:, 2].argmin(), v[:, 2].argmax()]], v[:, 0].min(), v[:, 0].max(), v[:, 1].min(), v[:, 1].max()))
    print('%d found' % len(r))
    if not r: raise SystemExit(1)
if len(o['near']) == 3:
    p = np.array(o['near']); D = [(np.linalg.norm(part([i])[0] - p, axis=1).min(), N[i]) for i in range(len(N))]; print('nearest parts:'); [print('  %.1f mm  %s' % x) for x in sorted(D)[:10]]
sel = pick(o['names']) if o['names'] else []
if o['names'] and not sel: raise SystemExit('no part with these names; look them up with --find')
if o['export']: ids = sel or [i for i in range(len(N)) if o['system'] == 'both' or K[i] == (o['system'] == 'bones')]; v, f = part(ids); save(o['export'], v, f); report('exported %d parts' % len(ids), v, f)
if o['picture']:
    rest = [i for i in range(len(N)) if i not in set(sel)]; M = [i for i in rest if K[i] == 0]; B = [i for i in rest if K[i] == 1]; P = [(*part(M), (.55, .5, .48) if sel else (.62, .3, .26)), (*part(B), (.8, .77, .68))] + ([(*part(sel), (.75, .12, .08))] if sel else []); picture(o['picture'], P, [(a - 90, 5) for a in o['views']], focus=o['focus'] if len(o['focus']) == 4 else None)
done()
