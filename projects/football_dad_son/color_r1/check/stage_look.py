"""render one spot at every stage (intake frame; post-soles meshes are z - 1.0 and turned meshes turned back).
usage: stage_look.py out.png cx cy cz half yaw mode"""
import sys; sys.path.insert(0, 'projects/football_dad_son/color_r1')
import numpy as np, rv
C = 'projects/football_dad_son/color_r1/'
out, cx, cy, cz, half, yaw, mode = sys.argv[1], *map(float, sys.argv[2:7]), sys.argv[7]
t = np.radians(-15); c, s = np.cos(t), np.sin(t); R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
ims = []
for nm in ['work/body_b.npz', 'work/clean.npz', 'work/compact.npz', 'work/soled.npz', 'creased/whole.npz', 'welded/whole.npz',
           'turned/fixed_s9b.npz', 'final/football_dad_son.npz']:
    z = np.load(C + nm); V = z['v'].astype(float)
    if 'turned' in nm or 'final' in nm:
        V = V @ R.T
    dz = 0 if nm.startswith('work/') and 'soled' not in nm else -1.0
    ims.append(rv.label(rv.Look(V, z['f'], z['l']).shot((cx, cy, cz + dz), half, yaw, 0, 400, mode=mode)[0], nm))
rv.grid(ims, 4).save(out)
