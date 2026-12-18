"""Groom-side seam (groom glue cap -> groom outside face) near each wrist, by outside colour. The visible line the
owner sees = groom cuff/sleeve edge (gold 3 front, white 2 back) meeting the hand on the bride part."""
import numpy as np
R = "projects/couple_green_saree/color_v8/ready/"
def seam(p):
    z = np.load(R + p); V = z["v"].astype(float); F = z["f"].astype(np.int64); cap = z["cap"].astype(bool); l = z["l"].astype(int)
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(F)), 3)
    o = np.lexsort((e[:, 1], e[:, 0])); e, fid = e[o], fid[o]
    s = (e[1:] == e[:-1]).all(1); a, b = fid[:-1][s], fid[1:][s]; x = cap[a] != cap[b]
    out = np.where(cap[a[x]], b[x], a[x]); return V[e[:-1][s][x]].mean(1), l[out]
G = seam("glasses/g_D.npz"); B = seam("final/bride_face3e.npz")
for nm, lo, hi, lab in (("front", [-16, -22, 120], [0, 0, 140], 3), ("back", [24, 8, 145], [42, 22, 162], 2)):
    lo, hi = np.array(lo), np.array(hi)
    for who, (P, L) in (("groom", G), ("bride", B)):
        m = (P > lo).all(1) & (P < hi).all(1)
        print(nm, who, {int(k): int(v) for k, v in zip(*np.unique(L[m], return_counts=True))})
    P, L = G; m = (P > lo).all(1) & (P < hi).all(1) & (L == lab); q = P[m]; c = q.mean(0)
    _, s, vt = np.linalg.svd(q - c); n = vt[2]
    print(f"  {nm} groom cuff loop: {len(q)} pts centre {c.round(2)} normal {n.round(3)} sv {s.round(1)} extent {np.ptp(q,0).round(2)}")
    np.save(f"projects/couple_green_saree/color_v8/cover/loop_{nm}.npy", q)
