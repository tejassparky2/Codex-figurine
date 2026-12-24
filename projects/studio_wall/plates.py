"""plates.py : the sign pieces of sign.py on 4 A1 plates -> projects/studio_wall/Y3D-Sign-<n>-A1.3mf (tool: scripts/a1_volumes_project.py)"""
import json, subprocess, sys, numpy as np
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D = Path('projects/studio_wall/w/s'); info = json.load(open(D / 'sign.json'))['pieces']; TPL = 'projects/coder_six_arms_order55/models/print_ready/Coder-Console-Screen-Bag-A1-v6.3mf'
size = lambda n: (info[n]['bounds'][2] - info[n]['bounds'][0], info[n]['bounds'][3] - info[n]['bounds'][1])
PL = {'1-Y-stem': ['stem'], '2-Y-left-arm+rs': ['arm_left', 'word2'], '3-Y-right-arm+3D': ['arm_right', 'word3'], '4-You+tubes': ['word1'] + ['tube'] * 5}
COL = dict(black=1, brown=2, gold=3, light=4); GAPY = 7
def plate(n):
    k = n.split('-')[0]; it = PL[n]; big = [p for p in it if p != 'tube']; H = sum(size(p)[1] for p in big) + GAPY * (len(big) - 1) + (30 if 'tube' in it else 0); y = -H / 2; a = []; g = 0; t = 0
    for p in it:
        g += 1
        if p == 'tube': c = (-80 + 40 * t, H / 2 - 10); t += 1
        else: c = (0, y + size(p)[1] / 2); y += size(p)[1] + GAPY
        for col, e in COL.items():
            f = D / f'{p}_{col}.npz'
            if not f.exists(): continue
            z = np.load(f); o = D / f'pl{k}_{g}{p.replace("_", "")}_{col}.npz'; v = z['v'] + np.array([c[0], c[1], 0]); assert abs(v[:, :2]).max() < 127, (p, abs(v[:, :2]).max()); np.savez(o, v=v, f=z['f']); a.append(f'{o}:{e}:{g}')
    r = subprocess.run([sys.executable, 'scripts/a1_volumes_project.py', TPL, f'projects/studio_wall/Y3D-Sign-{n}-A1.3mf', str(D / f'work{k}'), *a, 'colour1=#0E0E10', 'colour2=#4C2C21', 'colour3=#EFC304', 'colour4=#D7CAAB', 'layer_height=0.2', 'wall_loops=3',
        'sparse_infill_density=12%', 'top_shell_layers=5', 'bottom_shell_layers=4', 'enable_support=0', 'enable_prime_tower=0', 'brim_type=' + ('no_brim' if k == '4' else 'outer_only'), 'brim_width=5', 'top_surface_pattern=monotonicline', 'wall_generator=classic', 'detect_thin_wall=0',
        'flush=' + ','.join('0' if i == j else '900' for i in range(4) for j in range(4)), 'filament3.filament_max_volumetric_speed=9'], capture_output=True, text=True, encoding='utf8', errors='replace', timeout=170)
    return n, (r.stdout + r.stderr)[-1500:]
if __name__ == '__main__':
    want = sys.argv[1:] or [n[0] for n in PL]
    with ThreadPoolExecutor(2) as ex:
        for n, o in ex.map(plate, [n for n in PL if n[0] in want]): print('=====', n); print(o)
