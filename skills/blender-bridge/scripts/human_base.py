"""anatomical base meshes (Human Base Meshes, CC0, see assets/human/LICENSE.md): list, load, scale, subdivide, export, sheet
background:  human_base.py -- list
             human_base.py -- export hand hand16.npz --scale 6 --subdiv 2 --side L     (.npz = v, q in mm; .stl = triangles)
             human_base.py -- sheet parts.png [--only head,hand]                       (picture of the parts, front and side)
in a script: import human_base as hb; v, q = hb.load('head', scale=6, subdiv=1)        (mm, z up, front -Y)
             ob = hb.add('body_male', scale=6)                                         (object in the open scene, honours its unit scale)
levels: 0 = light cage (bend this one), 1 = with the scanned forms (default where it exists); subdiv adds smooth Catmull-Clark steps
"""
import bpy, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import argv, options, make_mesh

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'human')
INFO = dict(                                       # what it is, where its origin lies
    body_male='whole man, arms slightly out, with eyeballs; origin on the floor',
    body_female='whole woman, arms slightly out, with eyeballs; origin on the floor',
    head='head and neck with ears, loops for expressions; eyeballs and irises; origin under the neck',
    head_sculpt='same head with even quads for sculpting; eyeballs and irises; origin under the neck',
    hand='right hand with forearm stump, fingers down, back of the hand to the front; origin in the palm',
    foot='left foot with ankle, toes to the front; origin inside the foot',
    eye='one eyeball with bulging cornea, looking to the front, 34 mm: scale it to the 24 mm of the eyeballs in head and body; origin in the centre',
    skull='skull with lower jaw and teeth',
    jaw='inside of the mouth: upper and lower teeth with gums and palate')
SIDE = dict(hand='R', foot='L')                    # side that is stored; the other one is mirrored

def _get(z, k):
    v = np.cumsum(z[k + '_v'].T.astype(np.int64), axis=0) % 65536
    return v * float(z[k + '_s']) + z[k + '_o'], np.cumsum(z[k + '_q'].astype(np.int64)).reshape(-1, 4)

def _file(part):
    f = os.path.join(DATA, part + '.npz')
    if part not in INFO or not os.path.exists(f): raise SystemExit('no part %s, only %s' % (part, ', '.join(INFO)))
    return np.load(f)

def levels(part):
    return [int(k[1]) for k in _file(part).files if k[0] == 'L' and k.endswith('_s')]

def subdivide(v, q, n):
    """n Catmull-Clark steps; triangles are quads with the last index repeated"""
    if n < 1: return v, q
    m = bpy.data.meshes.new('_sub'); m.from_pydata(np.asarray(v).tolist(), [], [tuple(dict.fromkeys(f)) for f in q.tolist()])
    o = bpy.data.objects.new('_sub', m); bpy.context.scene.collection.objects.link(o)
    s = o.modifiers.new('s', 'SUBSURF'); s.levels = n; s.quality = 3
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); g = e.to_mesh()
    w = np.empty(len(g.vertices) * 3, np.float32); g.vertices.foreach_get('co', w)
    f = np.empty(len(g.loops), np.int32); g.loops.foreach_get('vertex_index', f)
    e.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.meshes.remove(m)
    return w.reshape(-1, 3).astype(float), f.reshape(-1, 4).astype(np.int64)

def pieces_of(part, scale=1., level=None, subdiv=0, side=None):
    """{'skin': (v, q), 'eye.L': ...} in mm; scale 6 = 1:6"""
    z = _file(part); L = levels(part); lv = max(L) if level is None else level
    if lv not in L: raise SystemExit('%s has only the levels %s; use subdiv for more' % (part, L))
    if side and part not in SIDE: raise SystemExit('side is only for ' + ', '.join(SIDE))
    if side and side not in ('L', 'R'): raise SystemExit('side is L or R')
    mir = bool(side) and side != SIDE[part]; out = {}
    names = [('skin', 'L%d' % lv)] + [(k[2:-2], k[:-2]) for k in z.files if k[0] == 'X' and k.endswith('_s')]
    for n, k in names:
        v, q = _get(z, k)
        if n == 'skin': v, q = subdivide(v, q, subdiv)
        if mir: v = v * (-1, 1, 1); q = np.where((q[:, 2] == q[:, 3])[:, None], q[:, [2, 1, 0, 0]], q[:, ::-1])
        out[n] = (v / scale, q)
    return out

def join(ps):
    V, Q, k = [], [], 0
    for v, q in ps: V.append(v); Q.append(q + k); k += len(v)
    return np.concatenate(V), np.concatenate(Q)

def load(part, scale=1., level=None, subdiv=0, side=None, eyes=True):
    """one mesh (v, q) in mm; eyes=False leaves the eyeballs out"""
    p = pieces_of(part, scale, level, subdiv, side); return join(list(p.values()) if eyes else [p['skin']])

def tris(q):
    """quads to triangles, without the empty ones"""
    t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); return t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]

def add(part, scale=1., name=None, collection=None, at=(0, 0, 0), **kw):
    """object in the open scene (scene units per mm from its unit scale); at in mm"""
    v, q = load(part, scale, **kw); return add_mesh(name or part, v + np.asarray(at, float), q, collection)

def add_mesh(name, v, q, collection=None):
    k = .001 / bpy.context.scene.unit_settings.scale_length; tri = q[:, 2] == q[:, 3]
    m = bpy.data.meshes.new(name); m.from_pydata((v * k).tolist(), [], q[~tri].tolist() + q[tri][:, :3].tolist()); m.shade_smooth()
    o = bpy.data.objects.new(name, m); (collection or bpy.context.scene.collection).objects.link(o); return o

def save(path, v, q):
    if path.lower().endswith('.npz'): np.savez_compressed(path, v=v.astype(np.float32), q=q.astype(np.int32))
    elif path.lower().endswith('.stl'):
        p = v[tris(q)].astype('<f4'); n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-20
        r = np.zeros(len(p), np.dtype([('n', '<f4', 3), ('p', '<f4', (3, 3)), ('a', '<u2')])); r['n'] = n; r['p'] = p
        with open(path, 'wb') as f: f.write(b'mm'.ljust(80, b' ') + np.uint32(len(p)).tobytes() + r.tobytes())
    else: raise SystemExit('write .npz or .stl')

def sheet(path, items, cell=300, views=((0, 'front'), (90, 'side'))):
    """picture with one column per (name, v, q) and one row per view; angle = turn about z in degrees"""
    path = os.path.abspath(path)
    if os.path.exists(path): os.remove(path)
    sc = bpy.data.scenes.new('_sheet'); sc.unit_settings.scale_length = .001; w = bpy.context.window
    keep = w.scene if w else None
    if w: w.scene = sc
    for c, (n, v, q) in enumerate(items):
        t = tris(q); s = .86 / np.ptp(v, 0).max(); mid = (v.max(0) + v.min(0)) / 2
        for r, (a, lab) in enumerate(views):
            a = np.radians(-a); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
            o = bpy.data.objects.new('p', make_mesh('p', (v - mid) @ R.T * s, t)); o.location = (c, 0, -r); sc.collection.objects.link(o)
        b = bpy.data.curves.new('t', 'FONT'); b.body = n; b.size = .07; b.align_x = 'CENTER'
        k = bpy.data.materials.get('_label') or bpy.data.materials.new('_label'); k.diffuse_color = (0, 0, 0, 1); b.materials.append(k)
        o = bpy.data.objects.new('t', b); o.location = (c, -1, .46); o.rotation_euler = (np.pi / 2, 0, 0); sc.collection.objects.link(o)
    W, H = len(items), len(views); cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = max(W, H + .08); cam.clip_end = 100
    o = bpy.data.objects.new('c', cam); o.location = ((W - 1) / 2, -20, -(H - 1) / 2 + .04); o.rotation_euler = (np.pi / 2, 0, 0); sc.collection.objects.link(o); sc.camera = o
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.show_cavity = True; sc.display.shading.cavity_type = 'BOTH'
    sc.display.shading.color_type = 'MATERIAL'; sc.display.shading.show_object_outline = False; sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x = cell * W; sc.render.resolution_y = int(cell * (H + .08)); sc.render.filepath = path; bpy.ops.render.render(write_still=True, scene=sc.name)
    if w: w.scene = keep
    bpy.data.scenes.remove(sc)
    if not os.path.exists(path): raise SystemExit('no picture written: ' + path)

if __name__ == '__main__':
    a, o = options(argv(), scale=1., level=-1, subdiv=0, side='', only='', cell=300, skin=False)
    cmd = a[0] if a else 'list'; lv = None if o['level'] < 0 else o['level']
    if cmd == 'list':
        for p, t in INFO.items():
            v, q = load(p); print('PART %-12s %-9s %6d verts  %4d x %4d x %4d mm  %s' % (p, 'levels ' + '/'.join(map(str, levels(p))), len(v), *np.ptp(v, 0).round(), t))
    elif cmd == 'export':
        v, q = load(a[1], o['scale'], lv, o['subdiv'], o['side'] or None, eyes=not o['skin']); save(a[2], v, q); print('PART %s -> %s, %.1f x %.1f x %.1f mm' % (a[1], a[2], *np.ptp(v, 0)))
    elif cmd == 'sheet':
        sheet(a[1], [(p, *load(p)) for p in (o['only'].split(',') if o['only'] else INFO)], o['cell']); print('SHEET', a[1])
    else: raise SystemExit('list, export or sheet')
