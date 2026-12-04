"""Copy parts and add 'protect' (eye / teeth windows, faces turned to the head camera) for autocheck.
part_decal.py (eyes at --levels 2) was dropped: the face triangles are already 0.035 mm median (0.07 p90) at print
size, and it took the parts to 6.4 M / 5.9 M faces.  usage: protect_parts.py parts_in parts_out DZ"""
import json, sys, numpy as np
from pathlib import Path
S = 130 / 150; pin, pout, DZ = Path(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3])
pout.mkdir(exist_ok=True)
D = json.load(open('r4/design.json'))
for nm in ('groom', 'bride'):
    z = dict(np.load(pin / ('%s.npz' % nm))); V = z['v'].astype(float); F = z['f']
    fr = json.load(open('r4/%s/frame.json' % nm)); o = np.array(fr['origin']); M = np.array(fr['M'])
    T = (((V - [0, 0, DZ]) / S - o) @ M.T + [0, 0, 100])[F]; c = T.mean(1); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    front = n[:, 1] < -0.25 * np.linalg.norm(n, axis=1)
    wins = list(D[nm]['eyes'].values()) + ([D[nm]['teeth_box']] if 'teeth_box' in D[nm] else [])
    p = np.zeros(len(F), bool)
    for x0, x1, z0, z1 in wins:
        p |= (c[:, 0] >= x0) & (c[:, 0] <= x1) & (c[:, 2] >= z0) & (c[:, 2] <= z1)
    # was y < 0: the eye surface sits at y -7..+8 in the head frame, so only 34-44 % of the eye faces were protected
    z['protect'] = p & front & (c[:, 1] < 10); np.savez(pout / ('%s.npz' % nm), **z)
    print(nm, 'faces', len(F), 'protect', int(z['protect'].sum()))
