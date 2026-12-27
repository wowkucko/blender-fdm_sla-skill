"""Shared helpers of the model toolbox. Runs inside background Blender. All sizes in millimetres, z up, front = -Y."""
import bpy, os, sys, glob, importlib.util, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = time.time()
HOME = os.environ.get('MODEL_TOOLS') or os.path.join(os.path.expanduser('~'), 'blender-eszkozok')

def args(**defaults):
    """positionals and options; list default = takes several numbers/words until the next --option, False = flag"""
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; pos, opt, i = [], dict(defaults), 0
    while i < len(a):
        if not a[i].startswith('--'): pos.append(a[i]); i += 1; continue
        k = a[i][2:].replace('-', '_')
        if k not in defaults: raise SystemExit('unknown option --%s; known: %s' % (k, ' '.join('--' + x for x in defaults)))
        d = defaults[k]; i += 1
        if d is False: opt[k] = True; continue
        if isinstance(d, (list, tuple)):
            v = []
            while i < len(a) and not a[i].startswith('--'): v.append(a[i]); i += 1
            opt[k] = [float(x) for x in v] if d and isinstance(d[0], (int, float)) else v
        else: opt[k] = type(d)(a[i]) if d is not None else a[i]; i += 1
    return pos, opt

def tool(*p):
    f = os.path.join(HOME, *p)
    if not os.path.exists(f): raise SystemExit('missing: %s - run setup.ps1 first (see SKILL.md)' % f)
    return f

def addon(folder, sub=''):
    """register an unpacked add-on for this background session only; nothing is installed into the user's Blender"""
    d = tool('kod', folder, sub) if sub else tool('kod', folder); name = 'tb_' + folder
    s = importlib.util.spec_from_file_location(name, os.path.join(d, '__init__.py'), submodule_search_locations=[d]); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    # preferences are looked up under the package name, which only exists for installed add-ons
    if name not in bpy.context.preferences.addons: bpy.context.preferences.addons.new().module = name
    m.register(); return m

def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.unit_settings.system = 'METRIC'; return s

def tris(me):
    me.calc_loop_triangles(); q = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', q); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); return v.reshape(-1, 3).astype(float), q.reshape(-1, 3)

def weld(v, dec=4):
    u, i = np.unique(np.round(v, dec), axis=0, return_inverse=True); f = i.reshape(-1, 3); return u, f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]

def load(path):
    e = os.path.splitext(path)[1].lower()
    if e == '.npz':
        d = np.load(path); f = d['f'] if 'f' in d else d['q']; f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]) if f.shape[1] == 4 else f; return d['v'].astype(float), f.astype(np.int32)
    if e == '.stl':
        b = open(path, 'rb').read(); n = int.from_bytes(b[80:84], 'little')
        if len(b) == 84 + 50 * n: return weld(np.frombuffer(b, np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), n, 84)['v'].reshape(-1, 3).astype(float))
        bpy.ops.wm.stl_import(filepath=os.path.abspath(path)); o = bpy.context.object; v, f = tris(o.data); bpy.data.objects.remove(o); return v, f
    if e == '.obj':
        v, f = [], []
        for l in open(path):
            if l.startswith('v '): v.append([float(x) for x in l.split()[1:4]])
            elif l.startswith('f '):
                p = [int(x.split('/')[0]) - 1 for x in l.split()[1:]]; f += [(p[0], p[i], p[i + 1]) for i in range(1, len(p) - 1)]
        return np.array(v), np.array(f, np.int32)
    raise SystemExit('unknown file type: ' + path)

def save(path, v, f):
    e = os.path.splitext(path)[1].lower(); os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True); v = np.asarray(v, float); f = np.asarray(f)
    if e == '.npz': np.savez(path, v=v.astype(np.float32), f=f.astype(np.int32), q=f.astype(np.int32))      # q = same triangles, for the blender-bridge scripts
    elif e == '.stl':
        a = np.zeros(len(f), np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])); a['v'] = v[f]; n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); a['n'] = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
        with open(path, 'wb') as h: h.write(b'\0' * 80); h.write(len(f).to_bytes(4, 'little')); h.write(a.tobytes())
    elif e == '.obj':
        with open(path, 'w') as h: h.write(''.join('v %.5f %.5f %.5f\n' % tuple(x) for x in v)); h.write(''.join('f ' + ' '.join(str(i + 1) for i in x) + '\n' for x in f.tolist()))
    else: raise SystemExit('unknown file type: ' + path)

def obj(name, v, f, mat=None):
    f = np.asarray(f, np.int32); m = bpy.data.meshes.new(name); m.vertices.add(len(v)); m.vertices.foreach_set('co', np.asarray(v, np.float32).ravel()); m.loops.add(f.size); m.loops.foreach_set('vertex_index', f.ravel()); m.polygons.add(len(f)); m.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype=np.int32)); m.update(calc_edges=True); m.validate(); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o)
    if mat: m.materials.append(mat)
    return o

def edges(f):
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1).astype(np.int64); c = np.unique(e @ np.array([int(f.max()) + 1, 1]), return_counts=True)[1]; return int((c == 1).sum()), int((c > 2).sum())

def shells(n, f):
    l = np.arange(n); e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]]])
    while True:
        o = l.copy(); m = np.minimum(l[e[:, 0]], l[e[:, 1]]); np.minimum.at(l, e[:, 0], m); np.minimum.at(l, e[:, 1], m); l = l[l]
        if (l == o).all(): return l

def volume(v, f): return float(np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() / 6)

def report(tag, v, f):
    o, m = edges(f); print('%s: %d triangles, shells %d, open edges %d, edges with >2 faces %d, size %s mm, volume %.2f ml' % (tag, len(f), len(np.unique(shells(len(v), f)[np.unique(f)])), o, m, np.ptp(v, 0).round(1).tolist(), volume(v, f) / 1000)); return o == 0 and m == 0

def fuse(v, f, voxel):
    """one closed solid from any number of overlapping closed shells"""
    import openvdb as vdb
    t = vdb.createLinearTransform(voxel); U = None; l = shells(len(v), f)[f[:, 0]]
    order = np.argsort(l, kind='stable'); cut = np.flatnonzero(np.diff(l[order])) + 1; groups = np.split(order, cut)
    if len(groups) > 400: raise SystemExit('too many shells to fuse (%d)' % len(groups))
    for g in groups:
        q = f[g]; u, i = np.unique(q, return_inverse=True); w = v[u].astype(np.float32); i = i.reshape(-1, 3)
        x = vdb.FloatGrid.createLevelSetFromPolygons(w, triangles=i.astype(np.uint32), transform=t, halfWidth=3.)
        if U is None: U = x
        else: U.combine(x, min)      # signed distance: the smaller value is the union
    p, tr, qd = U.convertToPolygons(isovalue=0., adaptivity=0.); f2 = np.concatenate([tr, qd[:, [0, 1, 2]], qd[:, [0, 2, 3]]]).astype(np.int64); p = p.astype(float)
    if volume(p, f2) < 0: f2 = f2[:, ::-1]
    l = shells(len(p), f2)[f2[:, 0]]; vol = np.bincount(l, np.einsum('ij,ij->i', p[f2[:, 0]], np.cross(p[f2[:, 1]], p[f2[:, 2]])) / 6, len(p))      # trapped voids and crumbs
    f2 = f2[vol[l] > 2 * voxel ** 3]; u, i = np.unique(f2, return_inverse=True); return p[u], i.reshape(-1, 3)

def curve(name, pts, cyclic=False):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; s = c.splines.new('POLY'); s.points.add(len(pts) - 1); s.points.foreach_set('co', np.c_[np.asarray(pts, float), np.ones(len(pts))].ravel()); s.use_cyclic_u = cyclic; o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); return o

def path(pts, n):
    """n evenly spaced points on a smooth line through the given points, with a rotation-free frame"""
    p = np.asarray(pts, float).reshape(-1, 3); k = len(p)
    if k < 2: raise SystemExit('a path needs at least two points')
    if k > 2:
        q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
        for i in range(k - 1):
            a, b, c, d = q[i:i + 4]; t = np.linspace(0, 1, 60, endpoint=False)[:, None]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
        p = np.vstack(out + [p[-1:]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; u = np.linspace(0, s[-1], n); x = np.stack([np.interp(u, s, p[:, i]) for i in range(3)], 1)
    t = np.gradient(x, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; a = np.cross(t[0], (0, 0, 1) if abs(t[0][2]) < .9 else (0, 1, 0)); a /= np.linalg.norm(a); A = [a]
    for i in range(1, n): a = A[-1] - t[i] * (A[-1] @ t[i]); A.append(a / np.linalg.norm(a))
    A = np.array(A); return x, t, A, np.cross(t, A), s[-1], u

def tube(x, r, sides=16, flat=None):
    """closed tube along x with radius r(i); r may differ in the two directions"""
    n = len(x); t = np.gradient(x, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; a = np.cross(t[0], (0, 0, 1) if abs(t[0][2]) < .9 else (0, 1, 0)); a /= np.linalg.norm(a); A = [a]
    for i in range(1, n): a = A[-1] - t[i] * (A[-1] @ t[i]); A.append(a / np.linalg.norm(a))
    A = np.array(A); B = np.cross(t, A); g = np.arange(sides) * 2 * np.pi / sides; r = np.broadcast_to(np.asarray(r, float).reshape(-1, 1) if np.ndim(r) < 2 else r, (n, sides))
    v = (x[:, None] + (A[:, None] * np.cos(g)[None, :, None] + B[:, None] * np.sin(g)[None, :, None]) * r[:, :, None]).reshape(-1, 3); f = []
    i = np.arange(n - 1)[:, None] * sides; j = np.arange(sides)[None]; k = (j + 1) % sides; f = np.concatenate([np.stack([i + j, i + k, i + sides + k], -1).reshape(-1, 3), np.stack([i + j, i + sides + k, i + sides + j], -1).reshape(-1, 3)])
    c = len(v); v = np.vstack([v, x[0], x[-1]]); j = np.arange(sides); k = (j + 1) % sides; f = np.vstack([f, np.stack([np.full(sides, c), k, j], 1), np.stack([np.full(sides, c + 1), (n - 1) * sides + j, (n - 1) * sides + k], 1)])
    return v, (f if volume(v, f) > 0 else f[:, ::-1])

def join(parts):
    V, F, o = [], [], 0
    for v, f in parts: V.append(v); F.append(f + o); o += len(v)
    return np.vstack(V), np.vstack(F)

def picture(out, parts, views=((-90, 10),), size=700, focus=None):
    """quick clay picture: parts = [(v, f, (r, g, b))]; views = (azimuth, elevation) in degrees, -90 = from the front"""
    import math, tempfile
    sys.stdout.flush(); lock = os.path.join(tempfile.gettempdir(), 'model_toolbox_picture.lock')      # two background Blenders starting OpenGL at once can crash
    for _ in range(240):
        try: os.close(os.open(lock, os.O_CREAT | os.O_EXCL)); break
        except OSError:
            try:
                if time.time() - os.path.getmtime(lock) > 90: os.remove(lock); continue
            except OSError: pass
            time.sleep(.5)
    empty(); s = bpy.context.scene
    for i, (v, f, c) in enumerate(parts):
        m = bpy.data.materials.new('m%d' % i); m.diffuse_color = (*c, 1); obj('p%d' % i, v, f, m)
    s.render.engine = 'BLENDER_WORKBENCH'; h = s.display.shading; h.light = 'STUDIO'; h.color_type = 'MATERIAL'; h.show_cavity = True; h.cavity_type = 'BOTH'; h.show_shadows = True; w = bpy.data.worlds.new('w'); w.color = (.09, .095, .11); s.world = w; s.display.render_aa = '8'; s.render.resolution_x = s.render.resolution_y = size; s.view_settings.view_transform = 'Standard'
    P = np.vstack([v for v, _, _ in parts]); lo, hi = P.min(0), P.max(0); c = Vector((lo + hi) / 2); D = float(np.linalg.norm(hi - lo))
    if focus: c = Vector(focus[:3]); D = focus[3]
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = D * 1.02; cam.data.clip_start = .01; cam.data.clip_end = 1e5; row = []
    for i, (az, el) in enumerate(views):
        a, e = math.radians(az), math.radians(el); d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); cam.location = c + d * 3000; cam.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); fn = os.path.abspath(out) + '.%d.png' % i; s.render.filepath = fn; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(fn); x = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(x); row.append(x.reshape(size, size, 4)); bpy.data.images.remove(im); os.remove(fn)
    x = np.concatenate(row, 1); im = bpy.data.images.new('o', x.shape[1], size); im.pixels.foreach_set(x.ravel()); im.filepath_raw = os.path.abspath(out); im.file_format = 'PNG'; im.save(); print('picture', out)
    try: os.remove(lock)
    except OSError: pass

def done(ok=True):
    print('time %.0fs' % (time.time() - T0))
    if not ok: raise SystemExit(1)
