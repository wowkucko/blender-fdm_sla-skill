"""Cuts a closed part in two with a printable joint that turns (Click Joints add-on).
-- part.stl outdir --at x y z --axis x y z [--type ball|pin] [--diameter 0 = automatic] [--gap .2] [--picture p.png]
at: point inside the limb, axis: along the limb towards the half that carries the socket. Writes <part>_A.stl (ball) and <part>_B.stl (socket).
gap: 0.2 mm is the add-on's default for a snap fit. Resin is brittle: a ball that snaps in can break the socket, so use a tough resin or print this part in filament, and test one joint first."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tlib import *
pos, o = args(at=[0.], axis=[0., 0., 1.], type='ball', diameter=0., gap=.2, picture=''); v, f = load(pos[0]); report('in', v, f)
s = empty(); s.unit_settings.scale_length = .001; addon('click'); b = obj('part', v, f); bpy.context.view_layer.objects.active = b; b.select_set(True); g = s.click_joints; g.soort = 'KOGEL' if o['type'] == 'ball' else 'PEN'; g.as_bron = 'CURSOR'; g.speling_mm = o['gap']; g.uit_elkaar = False
if o['diameter']: g.kogel_mm = o['diameter']
s.cursor.location = o['at']; d = Vector(o['axis']).normalized(); s.cursor.rotation_mode = 'QUATERNION'; s.cursor.rotation_quaternion = d.to_track_quat('Z', 'Y'); bpy.context.view_layer.update(); print('joint:', bpy.ops.click_joints.plaats())
P = {x['cj_deel']: x for x in bpy.data.objects if x.get('cj_deel')}
if len(P) != 2: raise SystemExit('no joint made: %s' % ('too thin or too close here; choose a thicker spot or a smaller --diameter' if any('too_thin' in x.name for x in bpy.data.objects) else 'see the message above'))
a = P['A']; col = {'groen': 'good fit', 'oranje': 'tight, thin wall', 'rood': 'too thin'}; print('fit: %s | ball or pin diameter %.1f mm | wall around the socket %.2f mm | measured gap %s mm' % (col.get(a['cj_passing'], a['cj_passing']), 2 * a['cj_kogel_r'], a['cj_wand_mm'], a.get('cj_speling_gemeten_mm', '-')))
print('other measurements:', {k: (round(x, 2) if isinstance(x, float) else x) for k, x in a.items() if k.startswith('cj_') and any(w in k for w in ('bereik', 'graden')) and isinstance(x, (int, float, str))}); ok = True; R = {}
n = os.path.splitext(os.path.basename(pos[0]))[0]
for k in 'AB': x = P[k]; w, q = tris(x.data); M = np.array(x.matrix_world); w = w @ M[:3, :3].T + M[:3, 3]; R[k] = (w, q); save(os.path.join(pos[1], '%s_%s.stl' % (n, k)), w, q); w2, q2 = load(os.path.join(pos[1], '%s_%s.stl' % (n, k))); ok &= report(k, w2, q2)
T = {k: BVHTree.FromPolygons(R[k][0].tolist(), R[k][1].tolist()) for k in 'AB'}; deep = 0.
for k, w in (('A', 'B'), ('B', 'A')):
    for x in R[k][0].tolist():
        h = T[w].find_nearest(x, 3.); hit = 0; p = Vector(x); u = Vector((.577, .211, .789)).normalized()
        if h[0] is None or h[3] < .005: continue
        while True:      # odd number of walls on the way out = inside
            r = T[w].ray_cast(p, u)
            if r[0] is None: break
            hit += 1; p = r[0] + u * 1e-4
        if hit % 2: deep = max(deep, h[3])
print('the parts run into each other by %.3f mm at most' % deep); ok &= deep < .05
if o['picture']: w = R['B'][0] + np.array(d) * (4 * a['cj_kogel_r']); picture(o['picture'], [(*R['A'], (.6, .5, .4)), (w, R['B'][1], (.45, .55, .65))], ((-90, 5), (-40, 25)))
done(ok)
