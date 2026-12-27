"""Clay renders of an assembly on ONE contact sheet: a turntable and/or close-ups.
blender -b --factory-startup --python-exit-code 1 -P views.py -- OUT.png PARTS... [--turn 8] [--el 12]
        [--close az/el/width/x/y/z]... [--scene NAME] [--only prefix,prefix] [--size 700] [--cols 4] [--samples 10] [--keep]
PARTS: folder, .npz (v, q), .stl or .blend.  az 0 = seen from the front (-Y), 90 = from +X, 180 = from behind.
width = mm shown across the picture.  --keep also leaves the single pictures next to OUT."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *; from mathutils import Matrix; import math, tempfile
pos, o = options(argv(), turn=0, el=12., close=[], only='', scene='', size=700, cols=4, samples=10, keep=False); out = os.path.abspath(pos[0])
if os.path.exists(out): os.remove(out)          # a failed run must never leave an older picture behind
for x in list(bpy.data.objects): bpy.data.objects.remove(x)
P = load(pos[1:], o['only'], o['scene']); sc = bpy.context.scene
mat = bpy.data.materials.new('clay'); mat.use_nodes = True; b = mat.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.22, .22, .215, 1); b.inputs['Roughness'].default_value = .55
for n, (v, q) in P.items(): sc.collection.objects.link(bpy.data.objects.new(n, make_mesh(n, v, q, mat)))
lo = np.min([v.min(0) for v, _ in P.values()], 0); hi = np.max([v.max(0) for v, _ in P.values()], 0); c0 = (lo + hi) / 2; D = float(np.linalg.norm(hi - lo))
sc.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA', 'HIP'):
    try:
        p.compute_device_type = kind; p.get_devices(); g = [d for d in p.devices if d.type == kind]
        if g:
            for d in p.devices: d.use = d.type == kind
            sc.cycles.device = 'GPU'; break
    except Exception: pass
sc.cycles.samples = o['samples']; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 2; sc.render.use_persistent_data = True; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .75, .75, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .35
sc.render.resolution_x = sc.render.resolution_y = o['size']; nrm = lambda a: a / np.linalg.norm(a)
def place(ob, p, z):
    x = np.cross((0, 0, 1.), z); x = nrm(x) if np.linalg.norm(x) > 1e-6 else np.array((1., 0, 0)); y = np.cross(z, x); ob.matrix_world = Matrix([[*r, t] for r, t in zip(np.stack([x, y, z], 1).tolist(), p.tolist())] + [[0, 0, 0, 1]]); return x, y
V = [(360. * i / o['turn'], o['el'], D * .92, *c0) for i in range(o['turn'])] + [tuple(float(t) for t in s.split('/')) for s in o['close']]
tmp = tempfile.mkdtemp(); S = []; dist = 5 * D
for i, (az, el, width, *t) in enumerate(V):
    a, e = math.radians(az), math.radians(min(el, 89.9)); fw = np.array((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); t = np.array(t)
    cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); sc.collection.objects.link(co); r, u = place(co, t + fw * dist, fw); cd.sensor_width = 36; cd.lens = 36 * dist / width; cd.clip_start = 1; cd.clip_end = dist * 3; sc.camera = co; L = []
    for en, size, q in ((8e6, .7, fw * 1.9 + u * 1.1 - r * .9), (1.5e6, 1., fw * 1.9 + r * 1.2 + u * .25)):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = en * (D / 500) ** 2 * 1.2; l.size = size * D; lo_ = bpy.data.objects.new('l', l); sc.collection.objects.link(lo_); q = t + q * D; place(lo_, q, nrm(q - t)); L.append(lo_)
    f = (os.path.splitext(out)[0] + '_%d.png' % i) if o['keep'] else os.path.join(tmp, '%d.png' % i); sc.render.filepath = f; bpy.ops.render.render(write_still=True); S.append(image(f)[:, :, :4])
    for l in L: bpy.data.objects.remove(l)
C = min(o['cols'], len(S))
while len(S) % C: S.append(S[0] * 0)
save_image(np.concatenate([np.concatenate(S[k:k + C], 1) for k in range(0, len(S), C)], 0), out); print('VIEWS', len(V), 'pictures ->', out)
