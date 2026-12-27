"""Cloth that falls on a body and stays there: cape, hood, skirt, blanket, tablecloth. Uses Blender's own cloth simulation.
-- body.stl out.stl --center x y --size width depth [--round] [--hole r] [--z height of the cloth at the start] [--stiff .5] [--thickness 1.2] [--frames 90] [--grid 70] [--offset .3] [--shrink 1] [--picture p.png]
body: closed mesh in mm, upright. The cloth starts flat at --z (default: just above the body) and falls. With a neck hole start it just above the SHOULDERS, not above the head.
stiff: 0.05 silk (many fine folds), 0.5 cotton, 5 leather, 30 felt. thickness: 1-1.5 mm for resin, 2 mm for FDM. Tight clothes are not possible this way; build those from the body surface."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tlib import *
pos, o = args(center=[0., 0.], size=[100., 100.], round=False, hole=0., z=1e9, stiff=.5, thickness=1.2, frames=90, grid=70, offset=.3, shrink=1., picture=''); v, f = load(pos[0]); report('body', v, f); s = empty(); lo, hi = v.min(0), v.max(0); C = np.array((*o['center'], lo[2])); k = 1.7 / float((hi - lo).max())      # cloth settings are meant for life size
b = obj('body', (v - C) * k, f); bpy.context.view_layer.objects.active = b
if len(f) > 40000: d = b.modifiers.new('d', 'DECIMATE'); d.ratio = 40000 / len(f); bpy.ops.object.modifier_apply(modifier='d')
g = obj('ground', np.array([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], float), np.array([(0, 1, 2), (0, 2, 3)]))
for x in (b, g): c = x.modifiers.new('c', 'COLLISION').id_data.collision; c.thickness_outer = .012; c.thickness_inner = .05; c.cloth_friction = 15.
n = o['grid']; W = np.array(o['size']) * k; z = ((o['z'] if o['z'] < 1e8 else hi[2] + 1) - lo[2]) * k + .015
if o['hole'] or o['round']:      # rings of faces: even folds and a clean round opening
    r0 = o['hole'] * k; m = n; nr = n // 2; a = np.arange(m * 2) * np.pi / m; R = np.linspace(0, 1, nr + 1); G = []
    for t in R:
        e = np.stack([np.cos(a), np.sin(a)], 1)
        if not o['round']: q = e / np.abs(e).max(1)[:, None]; e = q * t + e * (1 - t)
        G.append(e * (max(r0, W.min() * .01) * (1 - t) + W / 2 * t))
    G = np.vstack(G); c = 2 * m; F = [(i * c + j, i * c + (j + 1) % c, (i + 1) * c + (j + 1) % c, (i + 1) * c + j) for i in range(nr) for j in range(c)]
    if not r0: F.append(tuple(range(c))[::-1])
else: X = np.linspace(-.5, .5, n + 1); G = np.array([(x, y) for y in X for x in X]) * W; F = [(i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j) for i in range(n) for j in range(n)]
rng = np.random.default_rng(1); me = bpy.data.meshes.new('cloth'); me.from_pydata(np.c_[G, z + rng.uniform(0, .002, len(G))].tolist(), [], F); c = bpy.data.objects.new('cloth', me); s.collection.objects.link(c); q = c.modifiers.new('k', 'CLOTH'); S = q.settings; S.quality = 7; S.mass = .25; S.tension_stiffness = S.compression_stiffness = 25; S.shear_stiffness = 10; S.bending_stiffness = o['stiff']; S.tension_damping = S.compression_damping = 10; S.bending_damping = .6; S.air_damping = 1.5; S.shrink_min = 1 - o['shrink']; K = q.collision_settings; K.use_self_collision = True; K.collision_quality = 3; K.distance_min = .008; K.self_distance_min = .008; K.friction = 10; K.self_friction = 5
q.point_cache.frame_start = 1; q.point_cache.frame_end = o['frames']; s.frame_start = 1; s.frame_end = o['frames']; last = None
for i in range(1, o['frames'] + 1):
    s.frame_set(i)
    if i >= o['frames'] - 1: dg = bpy.context.evaluated_depsgraph_get(); w = tris(bpy.data.meshes.new_from_object(c.evaluated_get(dg)))[0]; move = None if last is None else np.linalg.norm(w - last, axis=1).max() / k; last = w
if not np.isfinite(w).all(): raise SystemExit('the simulation exploded; use a higher --stiff or a coarser --grid')
q0 = w / k + C; T = BVHTree.FromPolygons(v.tolist(), f.tolist()); bad = 0
for i, x in enumerate(q0.tolist()):
    h = T.find_nearest(x, 12.)
    if h[0] is not None and (Vector(x) - h[0]).dot(h[1]) < o['offset']: bad += (Vector(x) - h[0]).dot(h[1]) < 0; q0[i] = np.array(h[0] + h[1] * o['offset'])
e = np.array([len(x) for x in F]); m2 = bpy.data.meshes.new('c2'); m2.from_pydata(q0.tolist(), [], F); c2 = bpy.data.objects.new('c2', m2); s.collection.objects.link(c2); x = c2.modifiers.new('u', 'SUBSURF'); x.levels = 1; x = c2.modifiers.new('s', 'SOLIDIFY'); x.thickness = o['thickness']; x.offset = 1.; dg = bpy.context.evaluated_depsgraph_get(); a, t = tris(bpy.data.meshes.new_from_object(c2.evaluated_get(dg)))
if volume(a, t) < 0: t = t[:, ::-1]
a, t = fuse(a, t, max(o['thickness'] / 5, .12)); q1 = a[::9]; ins = np.mean([h[0] is not None and (Vector(x) - h[0]).dot(h[1]) < -.05 for x in q1.tolist() for h in (T.find_nearest(x, 8.),)]); save(pos[1], a, t); ok = report('cloth', a, t); print('cloth from z %.1f to %.1f mm (body %.1f to %.1f) | still moving %.2f mm in the last frame | points pushed out of the body %d of %d | inside the body afterwards %.2f %%' % (a[:, 2].min(), a[:, 2].max(), lo[2], hi[2], move, bad, len(q0), 100 * ins))
if ins > .03: print('WARNING: the body shows through in places; use a larger --offset')
if a[:, 2].max() < lo[2] + .15 * (hi[2] - lo[2]): print('WARNING: the cloth slid down to the ground; make the hole smaller or start with a lower --z'); ok = False
if o['picture']: picture(o['picture'], [(a, t, (.55, .22, .2)), (v, f, (.6, .6, .62))], ((-90, 5), (-40, 30), (90, 5)))
done(ok)
