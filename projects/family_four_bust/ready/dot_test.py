"""dot_test.py : small boy's two eyes with four dot shapes, sliced; which one is laid in every layer?"""
import json, subprocess, sys, shutil, numpy as np; from pathlib import Path
R = 'projects/family_four_bust/'; P = sys.executable; pal = open(R + 'color_r1/pal.txt').read().strip(); M = dict(b2R=((64.334, -20, 63.681), 424, 424, 281), b2L=((73.881, -20, 64.215), 435, 429, 281)); D = Path(R + 'ready/dt'); D.mkdir(exist_ok=True)
subprocess.run([P, 'scripts/auto/poly_paint.py', 'look', R + 'parts/e4/small.npz', str(D), '--pal', pal] + [f"--at={k}:{v[0][0]},{v[0][1]},{v[0][2]}:2:0,0" for k, v in M.items()], check=True, capture_output=True)
t = np.linspace(0, 2 * np.pi, 120, endpoint=False); T = {'A': dict(b2R=(.45, 2, .15, .20), b2L=(.50, 2, .12, .17)), 'B': dict(b2R=(.40, 3.2, .18, .23), b2L=(.45, 3.2, .14, .20))}
for n, q in T.items():
    J = []; A = []
    for k, (r, p, ox, oz) in q.items():
        at, x, y, rr = M[k]; e = 2 / p; X = x - ox / .004 + r / .004 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** e; Y = y - oz / .004 + r / .004 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** e; J.append({'view': k, 'to': 'white', 'from': ['black'], 'poly': np.c_[X, Y].round(1).tolist(), 'smooth': .02, 'deep': .3, 'fine': .12}); A.append(f'{at[0] + (x - ox / .004 - 500) * .004:.3f},{at[2] - (y - oz / .004 - 500) * .004:.3f},{r}')
    (D / f'{n}.json').write_text(json.dumps(J)); d = D / n; d.mkdir(exist_ok=True); print(n, subprocess.run([P, 'scripts/auto/poly_paint.py', 'paint', R + 'parts/e4/small.npz', str(D), str(d / 'small.npz'), '--pal', pal, '--do', str(D / f'{n}.json')], capture_output=True, text=True).stdout[-300:])
    subprocess.run(['bash', R + 'ready/build.sh', str(d).replace('\\', '/'), 'small', 'dottest'], capture_output=True); g = R + 'ready/small/slice/plate_1.gcode'; print(subprocess.run([P, R + 'ready/dots.py', g, R + 'ready/small/n.npz'] + A, capture_output=True, text=True).stdout, flush=True)
