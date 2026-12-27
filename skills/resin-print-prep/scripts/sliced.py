"""Checks a finished sliced resin file (.ctb, .goo ...) with UVtools before it goes to the printer. Only reads the file.
blender -b --factory-startup -P sliced.py -- file.ctb [--quick] [--island .1] [--trap 5] [--list 12] [--report r.txt]          (plain python works too)
Prints the print settings, then islands (parts that start in mid-air), resin traps and suction cups with height and place.
--quick looks for islands only. A full 12K plate takes 2-6 minutes, run it in the background. island: smallest area in mm2, trap: smallest volume in mm3 that is listed."""
import sys, os, re, subprocess, time, shutil
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
if not a or a[0].startswith('--'): raise SystemExit(__doc__)
opt = lambda k, d: type(d)(a[a.index('--' + k) + 1]) if '--' + k in a else d
F = os.path.abspath(a[0]); U = next((x for x in (os.environ.get('UVTOOLS'), r'C:\Program Files\UVtools\UVtoolsCmd.exe', shutil.which('UVtoolsCmd')) if x and os.path.exists(x)), None); t0 = time.time()
if not U: raise SystemExit('UVtools is not installed: winget install PTRTECH.UVtools (or set UVTOOLS to UVtoolsCmd.exe)')
if not os.path.exists(F): raise SystemExit('no such file: ' + F)
def run(*c):
    r = subprocess.run([U, *c], capture_output=True, text=True, encoding='utf8', errors='replace', stdin=subprocess.DEVNULL); return [x.strip() for x in re.split(r'[\r\n]+', r.stdout + '\n' + r.stderr) if x.strip()]
P = {}
for l in run('print-properties', F, '--partial-mode'):
    m = re.match(r'(\w+): (.*)$', l)
    if m: P.setdefault(m[1], m[2])
try: W, H, X, Y, Z, N = (float(P[k]) for k in ('DisplayWidth', 'DisplayHeight', 'ResolutionX', 'ResolutionY', 'LayerHeight', 'LayerCount'))
except (KeyError, ValueError): raise SystemExit('UVtools could not read this file')
px, py = W / X, H / Y; g = lambda k: P.get(k, '?'); print('%s | plate %.0f x %.0f mm, pixel %.0f x %.0f um | layer %.3f mm, %d layers, %s mm high' % (g('MachineName'), W, H, px * 1000, py * 1000, Z, N, g('PrintHeight')))
print('exposure %s s, first %s layers %s s, transition %s | rest before light %s s | lift %s mm (first %s) | printer time %.1f h | resin %.0f g' % (g('ExposureTime'), g('BottomLayerCount'), g('BottomExposureTime'), g('TransitionLayerCount'), g('WaitTimeBeforeCure'), g('LiftHeight'), g('BottomLiftHeight'), float(P.get('PrintTime', 0)) / 3600, float(P.get('MaterialGrams', 0))))
L = run('print-issues', F, '-i', '-e', *([] if '--quick' in a else ['-r', '-s']), '--sort-area', '--memory-reserve', '4', '--cache-max', '6')
if opt('report', ''): open(opt('report', ''), 'w', encoding='utf8').write('\n'.join(x for x in L if '%' not in x))
if not any(l.startswith('Issues:') for l in L): print('\n'.join(L[-5:])); raise SystemExit('the check did not finish')
I = {}
for l in L:
    m = re.match(r'(\w+), (\d+)(?:-(\d+))?.*?, (\d+)px([23]), \{X=(\d+),Y=(\d+),Width=(\d+),Height=(\d+)', l)
    if m: k = m[1]; s, e, n, q, x, y, w, h = int(m[2]), int(m[3] or m[2]), int(m[4]), m[5], *map(int, m.group(6, 7, 8, 9)); I.setdefault(k, []).append((n * px * py * (Z if q == '3' else 1), s, e, (x + w / 2) * px, (y + h / 2) * py, w * px, h * py))
    elif re.match(r'EmptyLayer', l): I.setdefault('EmptyLayer', []).append((0, 0, 0, 0, 0, 0, 0))
bad = 0
for k, name, lim, unit in (('Island', 'islands', opt('island', .1), 'mm2'), ('ResinTrap', 'resin traps', opt('trap', 5.), 'mm3'), ('SuctionCup', 'suction cups', opt('trap', 5.), 'mm3')):
    if k != 'Island' and '--quick' in a: continue
    A = sorted(I.get(k, []), reverse=True); B = [x for x in A if x[0] >= lim]; bad += len(B); print('%s: %d of %g %s or more (%d with the tiny ones)' % (name, len(B), lim, unit, len(A)))
    for x in B[:opt('list', 12)]: print('   %8.2f %s at height %.1f%s mm, plate x %.0f y %.0f mm, %.1f x %.1f mm wide' % (x[0], unit, x[1] * Z, '-%.1f' % (x[2] * Z) if x[2] > x[1] else '', x[3], x[4], x[5], x[6]))
print('(plate x, y are coordinates in the file%s)' % ('; it is stored mirrored, so left and right may be swapped in the slicer' if g('DisplayMirror') not in ('None', '?') else ''))
print('empty layers: %d' % len(I.get('EmptyLayer', []))); print('RESULT: %s | %.0f s' % ('nothing serious found' if not bad else '%d places to look at in the slicer' % bad, time.time() - t0))
