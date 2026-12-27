"""Slices parts with the installed Bambu Studio and reports time, filament and support.   -- out.3mf part.stl [part2.stl ...]
   [--support auto|plate|off] [--filament NAME] [--process NAME] [--machine NAME] [--bed "Textured PEI Plate"] [--set key=value ...] [--copies N]
The parts keep their orientation; they are only arranged on the plate. --support auto = tree supports where needed, plate = tree supports that stand on the
plate only, off = none. The .3mf opens in Bambu Studio with the settings inside: look through the layer preview there. Nothing is sent to a printer."""
import glob, os, re, shutil, subprocess, sys, tempfile, zipfile; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flib import *
P, o = args(); EXE = os.path.join(os.environ.get('ProgramFiles', r'C:\Program Files'), 'Bambu Studio', 'bambu-studio.exe'); ROOT = os.path.join(os.path.dirname(EXE), 'resources', 'profiles', 'BBL'); USER = os.path.join(os.environ.get('APPDATA', ''), 'BambuStudio', 'user')
if not os.path.exists(EXE): raise SystemExit('Bambu Studio is not installed here: use check.py and slice by hand')
if len(P) < 2: raise SystemExit('usage: out.3mf part.stl ...')
W = tempfile.mkdtemp(prefix='fdm_')
def find(kind, name):
    h = glob.glob(os.path.join(ROOT, kind, '**', glob.escape(name) + '.json'), recursive=True) or glob.glob(os.path.join(USER, '*', kind, '**', glob.escape(name) + '.json'), recursive=True); return h[0] if h else None
def preset(kind, name, extra=()):
    """a preset with everything it inherits written out, the way the command line wants it"""
    r = {}; n = name
    while n:
        f = find(kind, n)
        if not f: raise SystemExit('no %s preset called "%s"' % (kind, n))
        j = json.load(open(f, encoding='utf-8-sig'))
        for k, v in j.items(): r.setdefault(k, v)
        n = j.get('inherits')
    r.pop('inherits', None); r['from'] = 'system'; r['type'] = kind; r.update(extra); f = os.path.join(W, kind + '.json'); json.dump(r, open(f, 'w', encoding='utf-8')); return f
mach = o.get('machine', 'Bambu Lab P1P 0.4 nozzle'); proc = o.get('process', '0.20mm Standard @BBL P1P'); fil = o.get('filament'); fil = fil or next(x for x in ('SUNLU PETG Flow Rate Calibrated', 'Generic PETG') if find('filament', x)); sup = o.get('support', 'auto')
ex = {'enable_support': '0' if sup == 'off' else '1', 'support_on_build_plate_only': '1' if sup == 'plate' else '0'}; st = o.get('set', [])
for s in ([st] if isinstance(st, str) else st): k, x = s.split('=', 1); ex[k] = x
name = os.path.basename(P[0]); parts = [os.path.abspath(p) for p in P[1:]] * int(o.get('copies', 1)); cmd = [EXE, '--debug', '1', '--load-settings', preset('machine', mach) + ';' + preset('process', proc, ex), '--load-filaments', preset('filament', fil), '--curr-bed-type', o.get('bed', 'Textured PEI Plate'), '--arrange', '1', '--slice', '0', '--outputdir', W, '--export-3mf', name, *parts]
if os.path.exists(P[0]): os.remove(P[0])                   # an old result must not look like a new one
r = subprocess.run(cmd, capture_output=True, cwd=W, timeout=1500); j = os.path.join(W, 'result.json'); res = json.load(open(j, encoding='utf-8')) if os.path.exists(j) else {}
if r.returncode or not os.path.exists(os.path.join(W, name)): print('PROBLEM slicing failed:', res.get('error_string') or r.stderr[-500:].decode('utf-8', 'replace') or r.returncode); shutil.rmtree(W, ignore_errors=True); sys.exit(1)
print('%s | %s | %s | support: %s' % (mach, proc, fil, sup)); area = np.pi * 1.75 ** 2 / 4; dens = 1.24
for pl in res['sliced_plates']:
    g = open(os.path.join(W, 'plate_%d.gcode' % pl['id']), encoding='utf-8', errors='replace').read(); d = re.search(r'filament_density: ([\d.]+)', g); dens = float(d[1]) if d else dens; feat = ''; E = {}
    for l in g.splitlines():
        if l.startswith('; FEATURE:'): feat = l[11:].strip()
        elif l.startswith(('G1 ', 'G2 ', 'G3 ')) and ' E' in l and re.search(r' [XY]', l):
            x = re.search(r' E(-?[\d.]+)', l)
            if x and float(x[1]) > 0: E[feat] = E.get(feat, 0) + float(x[1])
    s = sum(x for k, x in E.items() if 'upport' in k); tot = sum(E.values()); t = pl['total_predication']; ts = sum(x for k, x in pl['feature_type_times'].items() if 'upport' in k); q = {k: round(x * area * dens / 1000, 1) for k, x in E.items()}
    print('plate %d: %d h %02d min, %.1f g filament | support %.1f g = %.0f %%, %.0f min | %s' % (pl['id'], t // 3600, t % 3600 // 60, sum(x['total_used_g'] for x in pl['filaments']), s * area * dens / 1000, 100 * s / max(tot, 1e-9), ts / 60, 'warning: ' + pl['warning_message'] if pl['warning_message'] else 'no warning'))
shutil.copy(os.path.join(W, name), P[0]); shutil.rmtree(W, ignore_errors=True); print('wrote', P[0])
