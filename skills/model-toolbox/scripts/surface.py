"""Presses a real surface (leather, bark, stone, fabric, metal...) into a closed model, using free ambientCG height maps (CC0).
-- --search leather                                      material names that have a height map
-- in.stl out.stl --material Leather037 --tile 30 --depth .4 [--detail .15] [--box x0 y0 z0 x1 y1 z1] [--fade 1] [--keep-bottom 1] [--invert] [--picture p.png]
or --image my_height_map.png instead of --material. tile = size of one repeat in mm, depth = highest to lowest point in mm.
Visible after printing: resin depth 0.15 mm or more with details above 0.2 mm; FDM (0.4 nozzle) depth 0.4 mm or more with details above 0.8 mm.
Texture the part BEFORE hollowing and cutting, and keep pegs and joint faces out with --box. detail = grid size of the new surface; halving it makes 4 times more triangles."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tlib import *; import json, re, zipfile, urllib.request, urllib.parse
pos, o = args(search='', material='', image='', tile=30., depth=.4, detail=.15, box=[0.], fade=1., keep_bottom=1., invert=False, picture=''); A = 'https://ambientcg.com/'
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (model toolbox)'}), timeout=60)
def query(**q): return json.load(get(A + 'api/v2/full_json?' + urllib.parse.urlencode(dict(type='Material', include='downloadData', **q))))['foundAssets']
if o['search']:
    for a in query(q=o['search'], limit=30, sort='Popular'): print(' ', a['assetId'], A + 'view?id=' + a['assetId'])
    raise SystemExit(0)
img = o['image']
if o['material']:
    m = o['material']
    if not re.fullmatch(r'[A-Za-z0-9_]+', m): raise SystemExit('odd material name')
    d = os.path.join(HOME, 'ambientcg'); img = os.path.join(d, m + '_height.jpg')
    if not os.path.exists(img):
        z = [x for a in query(id=m) for x in a['downloadFolders']['default']['downloadFiletypeCategories']['zip']['downloads'] if x['attribute'] == '1K-JPG']
        if not z or int(z[0]['size']) > 6e7: raise SystemExit('no usable 1K download for ' + m)
        os.makedirs(d, exist_ok=True); t = os.path.join(d, m + '.zip'); open(t, 'wb').write(get(A + 'get?file=' + urllib.parse.quote('%s_1K-JPG.zip' % m)).read())
        with zipfile.ZipFile(t) as q: n = [x for x in q.namelist() if x.endswith('_Displacement.jpg')]; b = q.read(n[0]) if n else b''
        os.remove(t)
        if not b: raise SystemExit(m + ' has no height map')
        open(img, 'wb').write(b); print('downloaded %s (CC0, ambientCG)' % m)
if not img or len(pos) != 2: raise SystemExit(__doc__)
v, f = load(pos[0]); ok = report('in', v, f); l = shells(len(v), f)[f[:, 0]]; vo = np.bincount(l, np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])))
if not ok: raise SystemExit('the model is not closed; repair it first')
if (vo < 0).any(): raise SystemExit('the model has inner cavities; put the texture on before hollowing')
area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1).sum() / 2; est = 2.4 * area / o['detail'] ** 2; print('surface %.0f mm2, about %.1f million triangles' % (area, est / 1e6))
if est > 9e6: raise SystemExit('too many triangles; use --detail %.2f or larger, or texture a smaller part' % (o['detail'] * (est / 9e6) ** .5 + .005))
im = bpy.data.images.load(os.path.abspath(img)); im.colorspace_settings.name = 'Non-Color'; W, H = im.size; x = np.empty(W * H * im.channels, np.float32); im.pixels.foreach_get(x); h = x.reshape(H, W, -1)[:, :, :3].mean(2)
px = o['tile'] / W; r = max(1, int(round(o['detail'] / px)));      # average away what the grid cannot carry
if r > 1: q = np.fft.rfft2(h); fy = np.fft.fftfreq(H)[:, None]; fx = np.fft.rfftfreq(W)[None]; h = np.fft.irfft2(q * np.exp(-2 * (np.pi * r * .5) ** 2 * (fx ** 2 + fy ** 2)), (H, W))
a, b = np.percentile(h, [1, 99]); h = np.clip((h - a) / max(b - a, 1e-6), 0, 1) - .5; h = -h if o['invert'] else h
v, f = fuse(v, f, o['detail']); n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); [np.add.at(n, f[:, i], fn) for i in range(3)]; n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); g = n.copy(); cnt = np.bincount(e[:, 0], minlength=len(v))[:, None]
for _ in range(6): s = np.stack([np.bincount(e[:, 0], g[e[:, 1], i], len(v)) for i in range(3)], 1); g = (g + s / np.maximum(cnt, 1)) / 2
g /= np.maximum(np.linalg.norm(g, axis=1), 1e-12)[:, None]
def samp(u, w): u, w = u / o['tile'] * W, w / o['tile'] * H; i, j = np.floor(u).astype(int), np.floor(w).astype(int); a, b = u - i, w - j; return h[j % H, i % W] * (1 - a) * (1 - b) + h[j % H, (i + 1) % W] * a * (1 - b) + h[(j + 1) % H, i % W] * (1 - a) * b + h[(j + 1) % H, (i + 1) % W] * a * b
w = np.abs(g) ** 6; w /= w.sum(1)[:, None]; D = samp(v[:, 1], v[:, 2]) * w[:, 0] + samp(v[:, 0] + 7.3, v[:, 2] + 3.1) * w[:, 1] + samp(v[:, 0] + 1.7, v[:, 1] + 5.9) * w[:, 2]; m = np.ones(len(v))
if len(o['box']) == 6: B = np.array(o['box']).reshape(2, 3); m = np.clip(np.minimum(v - B.min(0), B.max(0) - v).min(1) / max(o['fade'], 1e-6), 0, 1)
if o['keep_bottom'] > 0: m *= np.clip((v[:, 2] - v[:, 2].min() - .05) / o['keep_bottom'], 0, 1)
v2 = v + g * (D * m * o['depth'])[:, None]; t = np.cross(v2[f[:, 1]] - v2[f[:, 0]], v2[f[:, 2]] - v2[f[:, 0]]); turned = np.mean(np.einsum('ij,ij->i', t, fn) < 0); s = D[m > .99] * o['depth']; save(pos[1], v2, f); ok = report('out', v2, f)
if not len(s): raise SystemExit('the box touches nothing')
print('textured %.0f %% of the surface | relief %.2f mm (5-95 %% of points) | folded triangles %.3f %%' % (100 * np.mean(m > .5), np.percentile(s, 95) - np.percentile(s, 5), 100 * turned))
if turned > .002: print('WARNING: the surface folds over itself; lower --depth or raise --tile'); ok = False
if o['picture']: picture(o['picture'], [(v2, f, (.5, .36, .26))], ((-90, 5), (-40, 25)))
done(ok)
