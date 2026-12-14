"""PORT round item 3 (bride): spots for port_r1j/k7_crease_fix.py (the r1j C5 crease tool) on the a|b boundaries the
owner circled: neck circles (a) her right / (b) her left at the necklace top, her left ear rim, earring top, her left
temple hairline.  Boundary points are taken from the mesh in the bride frame (u right, v up), spaced, front-facing.
Also writes port_r1j/work/bride_j_protect.npy = eyes | brows (black faces of the j3 brow pads) so k7 never moves them.
usage: p_item3_spots.py IN.npz OUT_spots.json"""
import sys, json
import numpy as np
sys.path.insert(0, '.'); import v8
z = np.load(sys.argv[1]); V = z['v'].astype(float); F = z['f'].astype(np.int64); L = z['l']; per = z['person']
o, R, U, N, D = v8.frame('bride')
c = V[F].mean(1); q = c - o; u, v, n = q @ R, q @ U, q @ N
e1 = V[F[:, 1]] - V[F[:, 0]]; e2 = V[F[:, 2]] - V[F[:, 0]]; fn = np.cross(e1, e2); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12
E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(F)), 3)
key = E[:, 0] * len(V) + E[:, 1]; oo = np.argsort(key); k = key[oo]; s = np.flatnonzero(k[1:] == k[:-1])
a_, b_ = fid[oo][s], fid[oo][s + 1]
REG = {  # name: (a, b, u0, u1, v0, v1, step, rad, band)
    "neckA": (3, 0, -8.5, -0.5, -17.5, -11.0, 1.1, 0.9, 0.6),
    "neckB": (3, 0, 2.5, 9.5, -19.5, -11.5, 1.1, 1.0, 1.0),
    "ear":   (0, 1, 8.5, 12.0, -1.5, 1.5, 0.9, 0.8, 0.5),
    "ering": (3, 0, 8.5, 11.0, -5.8, -4.0, 0.7, 0.6, 0.4),
    "temple": (0, 1, 4.5, 9.0, 4.0, 9.0, 1.2, 1.0, 0.5),
}
spots = []
for name, (a, b, u0, u1, v0, v1, step, rad, band) in REG.items():
    sel = (((L[a_] == a) & (L[b_] == b)) | ((L[a_] == b) & (L[b_] == a))) & (per[a_] == 1) & (per[b_] == 1)
    m = (u > u0) & (u < u1) & (v > v0) & (v < v1) & (fn @ N > 0.15)
    sel &= m[a_] & m[b_]
    P = (c[a_[sel]] + c[b_[sel]]) / 2
    P = P[np.lexsort(((P - o) @ U, (P - o) @ R))]
    kept = []
    for p in P:
        if all(np.linalg.norm(p - x) > step for x in kept):
            kept.append(p)
    for i, p in enumerate(kept):
        spots.append(dict(name=f"{name}_{i}", at=np.round(p, 4).tolist(), a=a, b=b, rad=rad, band=band))
    print(name, len(kept))
json.dump({"bride": spots}, open(sys.argv[2], "w"), indent=1)
# protect: eyes (j eye mask) + brow pads (black, |u| 1.5..8, v 0.6..4.2, front)
eye = np.load('port_r1j/work/bride_j_eye.npy').astype(bool)
brow = (L == 1) & (per == 1) & (np.abs(u) > 1.0) & (np.abs(u) < 8.5) & (v > 0.6) & (v < 4.2) & (n > -6)
np.save('port_r1j/work/bride_j_protect.npy', eye | brow)
print('protect', int(eye.sum()), int(brow.sum()))
