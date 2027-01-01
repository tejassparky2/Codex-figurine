"""dot_oval.py : flat oval dots (wide enough for the slicer, 3 layers high) on the small boy, two slices at once"""
import json, subprocess, sys, shutil, numpy as np; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
R = 'projects/family_four_bust/'; P = sys.executable; pal = open(R + 'color_r1/pal.txt').read().strip(); M = dict(b2R=((64.334, -20, 63.681), 424, 424), b2L=((73.881, -20, 64.215), 435, 429)); D = Path(R + 'ready/dt'); t = np.linspace(0, 2 * np.pi, 160, endpoint=False)
T = {'O1': dict(b2R=(.42, .24, 4), b2L=(.40, .24, 5)), 'O2': dict(b2R=(.39, .28, 4), b2L=(.44, .26, 3))}
def go(n):
    J, A = [], []; d = D / n; d.mkdir(exist_ok=True)
    for k, (w, h, p) in T[n].items():
        at, x, y = M[k]; e = 2 / p; X, Y = x - .25 / .004, y - .30 / .004; J.append({'view': k, 'to': 'white', 'from': ['black'], 'poly': np.c_[X + w / .004 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** e, Y + h / .004 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** e].round(1).tolist(), 'smooth': .01, 'deep': .3, 'fine': .1}); A.append(f'{at[0] + (X - 500) * .004:.3f},{at[2] - (Y - 500) * .004:.3f},{w}')
    (d / 'p.json').write_text(json.dumps(J)); subprocess.run([P, 'scripts/auto/poly_paint.py', 'paint', R + 'parts/e4/small.npz', str(D), str(d / 'small.npz'), '--pal', pal, '--do', str(d / 'p.json')], capture_output=True)
    b = (d / 'build.sh'); b.write_text(Path(R + 'ready/build.sh').read_text(encoding='utf8').replace('W=$J/ready/$k;', f'W=$J/ready/dt/{n}/w;').replace('$J/ready/$N', f'$J/ready/dt/{n}/$N'), encoding='utf8', newline='\n'); r = subprocess.run(['bash', str(b).replace('\\', '/'), str(d).replace('\\', '/'), 'small', 'dottest'], capture_output=True, text=True)
    return n, subprocess.run([P, R + 'ready/dots.py', str(d / 'w/slice/plate_1.gcode'), str(d / 'w/n.npz')] + A, capture_output=True, text=True).stdout or r.stdout[-400:] + r.stderr[-400:]
with ThreadPoolExecutor(2) as x:
    for n, s in x.map(go, T): print('=====', n, T[n]); print(s, flush=True)
