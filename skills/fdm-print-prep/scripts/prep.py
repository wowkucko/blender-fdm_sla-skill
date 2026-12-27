"""From finished pieces to a sliced plate in one call: orient, check, slice.   -- outdir piece.stl [piece2.stl ...]
   [--pins pins.stl ...] [--try 1] [--load x y z] [--name plate] [--support auto|plate|off] [--filament NAME] [--process NAME] [--machine NAME] [--set k=v ...]
--pins: files that already lie in their print pose. --try N: slices the best N directions of every piece and keeps the one with the least support
(then the shortest time; one with less than half of the plate contact only if it saves over 1 g); measured, not estimated, but N slicing runs per piece. Writes <outdir>/<piece>_print.stl, .pose.json, <piece>.log and <name>.3mf.
Up to three jobs run at once. Exit code 1 when a piece has a blocking fault or slicing fails."""
import os, re, subprocess, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
from flib import *; import bpy
P, o = args(); T0 = time.time(); HERE = os.path.dirname(os.path.abspath(__file__)); lst = lambda k: [str(x) for x in (o[k] if isinstance(o.get(k), list) else [o[k]] if k in o else [])]
if len(P) < 2: raise SystemExit('usage: outdir piece.stl ...')
out = os.path.abspath(P[0]); os.makedirs(out, exist_ok=True); names = [os.path.splitext(os.path.basename(p))[0] for p in P[1:]]; N = max(1, int(o.get('try', 1))); bad = []
if len(set(names)) < len(names): raise SystemExit('two pieces have the same file name')
big = sum(os.path.getsize(p) > 150e6 for p in P[1:]); pool = ThreadPoolExecutor(2 if big else 3)      # 150 MB = 3 million triangles
def run(script, *a):
    r = subprocess.run([bpy.app.binary_path, '-b', '--factory-startup', '--python-exit-code', '1', '-P', os.path.join(HERE, script + '.py'), '--', *map(str, a)], capture_output=True)
    t = '\n'.join(l for l in (r.stdout + b'\n' + r.stderr).decode('utf-8', 'replace').splitlines() if l.strip() and not re.match(r'Blender |nanobind| - leaked|.*color_management', l)); return r.returncode, t
opt = [x for k in ('support', 'filament', 'process', 'machine', 'bed', 'set') if k in o for x in ['--' + k, *lst(k)]]
def pick(t, k): m = re.search(k, t); return m[1] if m else '?'
def piece(i):
    src, n = P[1 + i], names[i]; f = os.path.join(out, n + '_print.stl'); cand = [f] + [f[:-4] + '_%d.stl' % k for k in range(2, N + 1)]
    for x in cand:
        if os.path.exists(x): os.remove(x)
    c, log = run('orient', src, '--pick', *range(1, N + 1), '--write', f, *(['--load', *lst('load')] if 'load' in o else []))
    if c or not os.path.exists(f): return n, None, ['orientation failed: ' + log[-300:]], ''
    cand = [x for x in cand if os.path.exists(x)]; note = ''; best = 0
    if len(cand) > 1:
        res = []
        for x in cand:
            t3 = x[:-4] + '.3mf'; c, t = run('slice', t3, x, *opt); log += '\n' + t; m = re.search(r': (\d+) h (\d+) min.*support ([\d.]+) g', t); res.append((float(m[3]), int(m[1]) * 60 + int(m[2])) if m else (1e9, 1e9))
            if os.path.exists(t3): os.remove(t3)
        flat = [float(m) for m in re.findall(r'(?m)^ +\d+ \|[^|]*\|[^|]*\| +(\d+) \|', log)]; ok = [k for k in range(len(res)) if not k or flat[k] >= flat[0] / 2 or res[k][0] < res[0][0] - 1]      # a wobbly stand must save at least 1 g
        best = min(ok, key=lambda k: res[k]); note = ' | measured support g / min per direction: ' + ', '.join('%.1f/%d' % r if r[0] < 1e9 else 'failed' for r in res) + ' -> no. %d' % (best + 1)
        if best:
            for e in ('.stl', '.pose.json'): os.replace(cand[best][:-4] + e, f[:-4] + e)
        for x in cand[1:]:
            for e in ('.stl', '.pose.json'):
                if os.path.exists(x[:-4] + e): os.remove(x[:-4] + e)
    c, t = run('check', f); open(os.path.join(out, n + '.log'), 'w', encoding='utf-8').write(log + '\n' + t); p = re.findall(r'(?:^|\n)PROBLEM (.*?)(?: \| \d+s)?(?=\n|$)', t) or (['check failed: ' + t[-300:]] if c else [])
    s = 'size %s | on the plate %s mm2 | needs support %s mm2 | islands %s | thin columns %s | under two lines %s %%' % (pick(t, r'size \[(.*?)\]'), pick(t, r'plate contact (\d+)'), pick(t, r'needs support: (\d+)'), pick(t, r'mid-air\): (\d+)'), pick(t, r'taller\): (\d+)') if 'thin upright' in t else '0', pick(t, r'two lines \([\d.]+\) ([\d.]+)'))
    if 'use a brim' in t: s += ' | use a brim'
    return n, f, p, s + note
R = list(pool.map(piece, range(len(names))))
for n, f, p, s in R:
    print('%s: %s' % (n, s or 'FAILED')); bad += ['%s: %s' % (n, x) for x in p]
f = [r[1] for r in R if r[1]] + [os.path.abspath(x) for x in lst('pins')]
if len(f) >= len(names) + len(lst('pins')):
    c, t = run('slice', os.path.join(out, o.get('name', 'plate') + '.3mf'), *f, *opt); print(t); bad += ['slicing failed'] if c else []
print('PROBLEM ' + '; '.join(bad) if bad else 'NO BLOCKING FAULT, details in the .log files', '| %.0fs' % (time.time() - T0)); sys.exit(1 if bad else 0)
