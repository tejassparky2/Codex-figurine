"""dot_small.py : can a dot as small as the picture's (0.62 / 0.68 mm) be laid?  One painted small boy, sliced with the usual settings, with thin-wall detection, and with the Arachne walls"""
import json, subprocess, sys, zipfile, shutil, numpy as np; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
R = 'projects/family_four_bust/'; P = sys.executable; pal = open(R + 'color_r1/pal.txt').read().strip(); M = dict(b2R=((64.334, -20, 63.681), 424, 424), b2L=((73.881, -20, 64.215), 435, 429)); D = Path(R + 'ready/dt'); d = D / 'S'; d.mkdir(exist_ok=True); J, A = [], []; t = np.linspace(0, 2 * np.pi, 90, endpoint=False)
for k, r in (('b2R', .31), ('b2L', .34)):
    at, x, y = M[k]; X, Y = x - .28 / .004, y - .29 / .004; J.append({'view': k, 'to': 'white', 'from': ['black'], 'poly': np.c_[X + r / .004 * np.cos(t), Y + r / .004 * np.sin(t)].round(1).tolist(), 'smooth': .02, 'deep': .3, 'fine': .1}); A.append(f'{at[0] + (X - 500) * .004:.3f},{at[2] - (Y - 500) * .004:.3f},{r}')
(D / 'S.json').write_text(json.dumps(J)); print(subprocess.run([P, 'scripts/auto/poly_paint.py', 'paint', R + 'parts/e4/small.npz', str(D), str(d / 'small.npz'), '--pal', pal, '--do', str(D / 'S.json')], capture_output=True, text=True).stdout[-160:])
subprocess.run(['bash', R + 'ready/build.sh', str(d).replace('\\', '/'), 'small', 'dottest'], capture_output=True); src = Path(R + 'ready/Family-3-Small-Boy-130mm-U1-upright-READY-dottest.3mf'); N = R + 'ready/small/n.npz'
def go(a):
    n, ch = a; o = (d / n).resolve(); shutil.rmtree(o, ignore_errors=True); o.mkdir(); f = o / 'x.3mf'
    with zipfile.ZipFile(src) as i, zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED, compresslevel=1) as w:
        for e in i.infolist():
            b = i.read(e)
            if e.filename.endswith('project_settings.config'): c = json.loads(b); c.update(ch); b = json.dumps(c, indent=1).encode()
            w.writestr(e.filename, b)
    subprocess.run(['C:/Program Files/Snapmaker_Orca/snapmaker-orca.exe', '--slice', '0', '--outputdir', str(o), str(f)], capture_output=True, timeout=300); return n, subprocess.run([P, R + 'ready/dots.py', str(o / 'plate_1.gcode'), N] + A, capture_output=True, text=True).stdout
with ThreadPoolExecutor(3) as x:
    for n, s in x.map(go, (('usual', {}), ('thin', {'detect_thin_wall': '1'}), ('arachne', {'wall_generator': 'arachne'}))): print('=====', n); print(s, flush=True)
