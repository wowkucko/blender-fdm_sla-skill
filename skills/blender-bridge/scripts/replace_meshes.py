# Template for the bridge (exec -File): put newly built parts into the user's scene. Copy it and fill in the four settings.
# Stops without touching anything if a mesh differs from the last saved copy (signature.py).
import bpy, numpy as np, json
HERE = r'C:/.../blender-bridge/scripts'; SCENE = 'MyScene'; SIG = r'C:/.../sig.json'
PARTS = {'Collection': {r'C:/.../part.npz': 'Object_name'}}      # .npz with v (n,3) and q (m,3); new objects go to the named collection
ns = {'__name__': 'x'}; exec(open(HERE + '/signature.py').read(), ns); now, then = ns['signature'](SCENE), json.load(open(SIG)); diff = [k for k in set(now) | set(then) if now.get(k) != then.get(k)]
if diff: result = {'STOP, changed by the user since the last copy': diff}
else:
    sc = bpy.data.scenes[SCENE]; new = []
    for col, ps in PARTS.items():
        for f, n in ps.items():
            d = np.load(f); v, q = d['v'].astype(np.float32), d['q'].astype(np.int32); m = bpy.data.meshes.new(n + '_new'); m.vertices.add(len(v)); m.vertices.foreach_set('co', v.ravel()); m.loops.add(q.size); m.loops.foreach_set('vertex_index', q.ravel()); m.polygons.add(len(q)); m.polygons.foreach_set('loop_start', np.arange(0, q.size, 3, dtype=np.int32)); m.update(calc_edges=True); m.shade_smooth(); o = sc.objects.get(n)
            if o is None: bpy.data.collections[col].objects.link(bpy.data.objects.new(n, m)); new.append(n)
            else:
                for mt in o.data.materials: m.materials.append(mt)
                old = o.data; o.data = m
                if old.users == 0: bpy.data.meshes.remove(old)
            m.name = n
    result = {'replaced': sum(map(len, PARTS.values())) - len(new), 'new': new}
