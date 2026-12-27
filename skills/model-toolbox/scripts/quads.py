"""Regular quad mesh from any closed mesh, with AutoRemesher (better for posing, Multires sculpting and smooth shading than voxel or triangle meshes).
-- in.stl|.obj|.npz out.obj [--quads 20000] [--adaptivity 1] [--sharp 90] [--picture p.png]
Prints how far the new surface is from the old one. It is a BASE for further modelling: hair and other fine relief get smoothed away, so do not replace a finished print part with it."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tlib import *; import subprocess, tempfile
pos, o = args(quads=20000, adaptivity=1., sharp=90., picture='', timeout=900); v, f = load(pos[0]); report('in ', v, f); exe = tool('autoremesher', 'autoremesher.exe')
if len(f) > 1_500_000: print('note: %d triangles is a lot for AutoRemesher; decimate or voxel-remesh a copy first if it takes too long' % len(f))
with tempfile.TemporaryDirectory() as d:
    a, b = os.path.join(d, 'i.obj'), os.path.join(d, 'o.obj'); save(a, v, f)
    r = subprocess.run([exe, '--input', a, '--output', b, '--report', os.path.join(d, 'r.txt'), '--target-quads', str(o['quads']), '--adaptivity', str(o['adaptivity']), '--sharp-edge', str(o['sharp'])], cwd=os.path.dirname(exe), capture_output=True, text=True, timeout=o['timeout'])
    if r.returncode or not os.path.exists(b): raise SystemExit('AutoRemesher failed (%d): %s' % (r.returncode, (r.stdout + r.stderr)[-400:]))
    t = open(b).read()
os.makedirs(os.path.dirname(os.path.abspath(pos[1])), exist_ok=True); open(pos[1], 'w').write(t); n = [len(l.split()) - 1 for l in t.splitlines() if l.startswith('f ')]; V, Q = load(pos[1]); ok = report('out', V, Q)
A, B = BVHTree.FromPolygons(v.tolist(), f.tolist()), BVHTree.FromPolygons(V.tolist(), Q.tolist()); rng = np.random.default_rng(0); D = [np.array([T.find_nearest(p)[3] for p in X[rng.choice(len(X), min(len(X), 20000), False)].tolist()]) for T, X in ((A, V), (B, v))]
print('faces %d, quads %.1f %% (asked for %d) | distance old to new: median %.3f, 99%% %.3f, max %.3f mm' % (len(n), 100 * np.mean(np.array(n) == 4), o['quads'], np.median(D[1]), np.percentile(D[1], 99), max(D[0].max(), D[1].max())))
if o['picture']: picture(o['picture'], [(V, Q, (.6, .6, .62))], ((-90, 5), (0, 5)))
if not ok: print('note: a few faces of the quad mesh share edges badly; fine for sculpting, but voxel-remesh the result before printing')
done()
