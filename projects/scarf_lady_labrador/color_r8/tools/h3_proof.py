"""h3_proof.py BEFORE.npz AFTER.npz : proof that only the hairline changed.  Vertices: the first len(BEFORE.v) of AFTER must be identical
(new vertices only on cut edges).  Faces: a BEFORE face kept verbatim in AFTER (same vertex triple) is compared by label; a BEFORE face
missing from AFTER was split.  Reports, in her face frame: changed / split area inside the face-feature box (-9.5 < u < 10.6, v < 5.8:
eyes, lids, brows, nose, mouth), below v = -1 (mouth, ears, body) and the rest (hairline)."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fgrid
a = np.load(sys.argv[1]); b = np.load(sys.argv[2]); Va, Fa, La = a["v"], a["f"].astype(np.int64), a["l"]; Vb, Fb, Lb = b["v"], b["f"].astype(np.int64), b["l"]
nv = len(Va); moved = np.linalg.norm(Vb[:nv] - Va, axis=1); print(f"old vertices moved: {(moved > 0).sum()} (max {moved.max():.6f} mm); new vertices {len(Vb) - nv}")
key = lambda F: np.sort(F, 1) @ np.array([1, nv * 4 + 7, (nv * 4 + 7) ** 2], dtype=object) if False else (np.sort(F, 1)[:, 0] * (2 ** 21) + np.sort(F, 1)[:, 1]) * (2 ** 21) + np.sort(F, 1)[:, 2]
ka = key(Fa); kb = key(Fb); ob = np.argsort(kb); pos = np.searchsorted(kb[ob], ka); pos = np.clip(pos, 0, len(kb) - 1); same = kb[ob][pos] == ka
lab_b = np.full(len(Fa), -1); lab_b[same] = Lb[ob][pos[same]]
split = ~same; relab = same & (lab_b != La)
A = 0.5 * np.linalg.norm(np.cross(Va[Fa[:, 1]] - Va[Fa[:, 0]], Va[Fa[:, 2]] - Va[Fa[:, 0]]), axis=1)
o, eu, ev, en = fgrid.frame(); C = Va[Fa].mean(1) - o; u = C @ eu; v = C @ ev
face = (u > -9.5) & (u < 10.6) & (v < 5.8) & (v > -1); low = v <= -1; rest = ~face & ~low
for nm, m in (("face-feature box (eyes/lids/brows/nose)", face), ("below v=-1 (mouth/ears/body)", low), ("rest (hairline)", rest)):
    print(f"{nm}: relabelled {relab[m].sum()} faces {A[relab & m].sum():.4f} mm2; split {split[m].sum()} faces {A[split & m].sum():.4f} mm2")
w = relab | split
if w.any(): print("changed faces span: u %.2f..%.2f  v %.2f..%.2f" % (u[w].min(), u[w].max(), v[w].min(), v[w].max()))
if os.environ.get("BINS"):
    for nm, m in (("face box", face), ("low", low)):
        mm = w & m
        if not mm.any(): continue
        bu = np.floor(u[mm]).astype(int); bv = np.floor(v[mm]).astype(int); k = bu * 1000 + bv; uk, inv = np.unique(k, return_inverse=True); ar = np.bincount(inv, A[mm])
        P = Va[Fa[mm]].mean(1); print(nm, "bins (u, v, mm2, world xyz):")
        for i in np.argsort(-ar)[:25]: print("  ", uk[i] // 1000 if uk[i] >= 0 else -((-uk[i]) // 1000), uk[i] % 1000 if uk[i] % 1000 < 500 else uk[i] % 1000 - 1000, round(ar[i], 3), np.round(P[inv == i].mean(0), 2))
