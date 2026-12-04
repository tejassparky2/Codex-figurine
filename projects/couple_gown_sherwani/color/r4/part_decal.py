"""Couple round 4, last colour step: eyes (and the bride's teeth) at sub-triangle resolution on each PART.
The parts are the whole-model triangles scaled 130/150 and shifted by DZ (relabel_parts.py prints it); 'src' = the
whole-model face, whole 'parent' = the printable face the head cameras render.  Each part is moved into the head
frame, decal_refine runs on the eye / teeth windows at --levels 2, then it is moved back.  'cap' and 'src' are carried
over by exact centroid match (refined faces are visible skin/eye faces, never caps).
usage: part_decal.py parts_in parts_out DZ [NAMES=groom,bride] [WHAT=eyes,teeth] [LEVELS=2] [WHOLE=whole/final_r4a.npz]
r4g: bride teeth only at levels 1 (rms 0.049 > 0.045 on whole faces; r3 sub-triangle teeth measured 0.035)."""
import json, subprocess, sys, numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
PY = sys.executable
DR = r'C:\Users\tejas\Documents\figurines\projects\white_tee_jeans\color\tools\decal_refine.py'
S = 130.0 / 150.0
pin, pout, DZ = Path(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3])
NAMES = (sys.argv[4] if len(sys.argv) > 4 else 'groom,bride').split(',')
WHAT = (sys.argv[5] if len(sys.argv) > 5 else 'eyes,teeth').split(',')
LEVELS = sys.argv[6] if len(sys.argv) > 6 else '2'
WHOLE = sys.argv[7] if len(sys.argv) > 7 else 'whole/final_r4a.npz'
pout.mkdir(exist_ok=True)
D = json.load(open('r4/design.json'))
W_ = np.load(WHOLE); wpar = W_['parent']
WT = cKDTree(((W_['v'].astype(float) * S) + [0, 0, DZ])[W_['f']].mean(1))     # 'src' is not a final_r2v index: match
for name in NAMES:
    z = dict(np.load(pin / ('%s.npz' % name)))
    fr = json.load(open('r4/%s/frame.json' % name)); o = np.array(fr['origin']); M = np.array(fr['M'])
    X0, X1, Z0, Z1 = fr['win']; PPM = fr['ppm']
    V = z['v'].astype(float); F = z['f'].astype(np.int64); src = z['src'].astype(np.int64)
    dm, jm = WT.query(V[F].mean(1))
    par = np.where(dm < 0.005, wpar[jm], -1)
    par = np.where(par >= 0, par, len(wpar) + 10**7)            # caps: an id no camera pixel has
    Q = ((V - [0, 0, DZ]) / S - o) @ M.T + [0, 0, 100.]
    tmp = 'r4/_p_%s_in.npz' % name
    np.savez(tmp, v=Q, f=F, l=z['l'], parent=par)
    wins = (list(D[name]['eyes'].values()) if 'eyes' in WHAT else []) + (
        [D[name]['teeth_box']] if 'teeth' in WHAT and 'teeth_box' in D[name] else [])
    a = [PY, DR, tmp, 'r4/%s/cls.npy' % name, 'r4/%s/ids.npy' % name, 'r4/_p_%s_out.npz' % name,
         '--cam', str(X0), str(Z1), str(PPM), '--levels', LEVELS, '--min-mm2', '0.05']
    for w in wins:
        a += ['--win'] + [str(x) for x in w]
    print(name, ' '.join(a[2:])); subprocess.run(a, check=True)
    r = dict(np.load('r4/_p_%s_out.npz' % name))
    V2 = (r['v'] - [0, 0, 100.]) @ M + o
    V2 = V2 * S + [0, 0, DZ]
    F2 = r['f']
    d, j = cKDTree(V[F].mean(1)).query(V2[F2].mean(1))
    exact = d < 1e-6
    cap = np.zeros(len(F2), bool); cap[exact] = z['cap'][j[exact]].astype(bool)
    src2 = np.full(len(F2), -2, np.int64); src2[exact] = src[j[exact]]
    out = dict(v=V2, f=F2, l=r['l'], cap=cap, src=src2)
    for k in z:
        if k not in out and k != 'protect' and len(z[k]) == len(F):
            print('  dropping per-face key', k)
    # protect (autocheck never flags it): the designed eye / teeth windows, faces turned to the head camera
    Tq = r['v'][F2]; cq = Tq.mean(1); nq = np.cross(Tq[:, 1] - Tq[:, 0], Tq[:, 2] - Tq[:, 0])
    front = nq[:, 1] < -0.25 * np.linalg.norm(nq, axis=1)
    prot = np.zeros(len(F2), bool)
    for x0, x1, z0, z1 in wins:
        prot |= (cq[:, 0] >= x0) & (cq[:, 0] <= x1) & (cq[:, 2] >= z0) & (cq[:, 2] <= z1)
    out['protect'] = prot & front & (cq[:, 1] < 0)
    np.savez(pout / ('%s.npz' % name), **out)
    print('%s: %d -> %d faces, caps kept %d of %d, max vertex drift back %.2e mm' % (
        name, len(F), len(F2), cap.sum(), z['cap'].sum(), np.abs(V2[:len(V)] - V).max()))
