"""list colour islands (components of each label smaller than max_mm2) inside a ball: usage isl.py npz x,y,z r [max_mm2]"""
import sys; sys.path.insert(0, '.')
import numpy as np, r6
d = dict(np.load(sys.argv[1])); c = np.array([float(t) for t in sys.argv[2].split(',')]); r = float(sys.argv[3])
mx = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
V, F, L = d['v'], d['f'], d['l']; cen = V[F].mean(1)
reg = r6.ball(V, F, c, r, cen)
fn, ar = r6.normals(V, F)
for lb in np.unique(L[reg]):
    lab, n = r6.components(F, reg & (L == lb))
    for k in range(n):
        m = lab == k; a = ar[m].sum()
        if a < mx:
            cc = (cen[m] * ar[m, None]).sum(0) / a
            # touches the ball border?
            print(f'label {lb} area {a:.4f} at {np.round(cc, 2)} faces {m.sum()} edge {np.linalg.norm(cc - c) > r - 0.5}')
