"""shared helpers: load parts from .npz (v, q) / .stl / .blend files or folders of them, small geometry checks"""
import bpy, os, sys, glob, numpy as np

def argv():
    return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []

def options(a, **defaults):
    """split ['x', '--h', '3'] into positionals and options (list default = repeatable, False = flag)"""
    pos, opt, i = [], {k: (list(v) if isinstance(v, list) else v) for k, v in defaults.items()}, 0
    while i < len(a):
        if a[i].startswith('--'):
            k = a[i][2:]; d = defaults[k]
            if d is False: opt[k] = True; i += 1; continue
            if isinstance(d, list): opt[k].append(a[i + 1])
            else: opt[k] = type(d)(a[i + 1]) if d is not None else a[i + 1]
            i += 2
        else: pos.append(a[i]); i += 1
    return pos, opt

def tris_of(me):
    me.calc_loop_triangles(); q = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', q)
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); return v.reshape(-1, 3), q.reshape(-1, 3)

def load(paths, only='', scene=''):
    """{name: (vertices, triangles)} in assembled coordinates; only = comma separated name prefixes,
    scene = take only this scene of a .blend (otherwise every mesh in the file, also from the user's other scenes)"""
    files, P = [], {}; keep = [x for x in only.split(',') if x]
    ok = lambda n: not keep or any(n.startswith(k) for k in keep)
    for p in paths:
        files += sorted(glob.glob(p + '/*.npz') + glob.glob(p + '/*.stl')) if os.path.isdir(p) else [p]
    for f in files:
        n, e = os.path.splitext(os.path.basename(f)); e = e.lower()
        if e == '.blend':
            with bpy.data.libraries.load(f) as (src, dst):
                if scene:
                    if scene not in src.scenes: raise SystemExit('no scene %s, only %s' % (scene, list(src.scenes)))
                    dst.scenes = [scene]
                else: dst.objects = [x for x in src.objects if ok(x)]
            obs = [o for o in dst.scenes[0].objects if ok(o.name)] if scene else [o for o in dst.objects if o is not None]
            for o in obs: bpy.context.scene.collection.objects.link(o)
            bpy.context.view_layer.update()
            for o in obs:
                if o.type == 'MESH':
                    v, q = tris_of(o.data); M = np.array(o.matrix_world); P[o.name] = ((v @ M[:3, :3].T + M[:3, 3]).astype(np.float32), q)
            for o in obs: bpy.data.objects.remove(o)
        elif not ok(n): continue
        elif e == '.npz':
            d = np.load(f); q = d['q']; q = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) if q.shape[1] == 4 else q; P[n] = (d['v'].astype(np.float32), q.astype(np.int32))
        elif e == '.stl':
            bpy.ops.wm.stl_import(filepath=f); o = bpy.context.object; P[n] = tris_of(o.data); bpy.data.objects.remove(o)
        else: raise SystemExit('unknown file type: ' + f)
    if not P: raise SystemExit('no parts found')
    return P

def make_mesh(name, v, q, mat=None):
    m = bpy.data.meshes.new(name); m.vertices.add(len(v)); m.vertices.foreach_set('co', np.asarray(v, np.float32).ravel())
    m.loops.add(q.size); m.loops.foreach_set('vertex_index', q.astype(np.int32).ravel()); m.polygons.add(len(q)); m.polygons.foreach_set('loop_start', np.arange(0, q.size, 3, dtype=np.int32))
    m.update(calc_edges=True); m.shade_smooth()
    if mat: m.materials.append(mat)
    return m

def bad_edges(q):
    """(open, used more than twice / wrongly turned) edges; (0, 0) = closed and consistently oriented"""
    e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 0]]]).astype(np.int64); N = int(q.max()) + 1
    k, c = np.unique(e @ np.array([N, 1]), return_counts=True); r = e @ np.array([1, N]); return int((~np.isin(k, r)).sum()), int((c > 1).sum())

def pieces(n, q):
    """label of the connected shell of every vertex"""
    lab = np.arange(n); e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]]])
    while True:
        old = lab.copy(); m = np.minimum(lab[e[:, 0]], lab[e[:, 1]]); np.minimum.at(lab, e[:, 0], m); np.minimum.at(lab, e[:, 1], m)
        while True:
            l2 = lab[lab]
            if (l2 == lab).all(): break
            lab = l2
        if (lab == old).all(): return lab

def image(path):
    i = bpy.data.images.load(os.path.abspath(path), check_existing=False); x = np.empty(i.size[0] * i.size[1] * 4, 'f4'); i.pixels.foreach_get(x); x = x.reshape(i.size[1], i.size[0], 4)[::-1].copy(); bpy.data.images.remove(i); return x

def resize(x, w, h):
    yy, xx = np.linspace(0, x.shape[0] - 1, h), np.linspace(0, x.shape[1] - 1, w); a, b = np.floor(yy).astype(int).clip(0, max(x.shape[0] - 2, 0)), np.floor(xx).astype(int).clip(0, max(x.shape[1] - 2, 0)); f, g = (yy - a)[:, None, None], (xx - b)[None, :, None]
    return (x[a][:, b] * (1 - g) + x[a][:, b + 1] * g) * (1 - f) + (x[a + 1][:, b] * (1 - g) + x[a + 1][:, b + 1] * g) * f

def save_image(x, path):
    x = x[::-1].copy(); x[..., 3] = 1; i = bpy.data.images.new('out', x.shape[1], x.shape[0]); i.pixels.foreach_set(x.astype('f4').ravel()); i.filepath_raw = os.path.abspath(path); i.file_format = 'PNG'; i.save()
