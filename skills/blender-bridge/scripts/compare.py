"""Reference picture crops above render crops, same height, one sheet.
blender -b --factory-startup --python-exit-code 1 -P compare.py -- OUT.png HEIGHT "photo.jpg|x0,y0,x1,y1|render.png[|x0,y0,x1,y1][|mirror]" ...
Pixel crops count from the top left corner; an empty crop = whole picture; mirror flips the render left-right."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *
a = argv(); H = int(a[1]); cols = []
if os.path.exists(a[0]): os.remove(a[0])
def crop(x, s):
    if not s: return x
    x0, y0, x1, y1 = map(int, s.split(',')); assert 0 <= x0 < x1 <= x.shape[1] and 0 <= y0 < y1 <= x.shape[0], 'crop outside the picture: %s of %dx%d' % (s, x.shape[1], x.shape[0]); return x[y0:y1, x0:x1]
for s in a[2:]:
    f = s.split('|'); m = 'mirror' in f; f = [x for x in f if x != 'mirror'] + ['']; A, B = crop(image(f[0]), f[1]), image(f[2]); B = crop(B[:, ::-1] if m else B, f[3])
    A, B = (resize(x, max(2, int(H * x.shape[1] / x.shape[0])), H) for x in (A, B)); w = max(A.shape[1], B.shape[1]); cols.append(np.concatenate([np.pad(x, ((0, 0), (0, w - x.shape[1]), (0, 0))) for x in (A, B)], 0))
save_image(np.concatenate(cols, 1), a[0]); print('COMPARE ->', a[0])
