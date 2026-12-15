"""k11_streak.py GROOM_IN.npz BRIDE.npz GROOM_OUT.npz: the two leftovers of r3j on the groom part (coordinator, r3k).
1. his kurta pokes through her gold chest band beside his button (seen from hero yaw +30 / +60): the groom's brown
   faces SEEN inside the gold band (screen: inside the closed gold mask, away from its outer edge) from 6 views, plus
   brown faces within 0.25 mm of those (the unseen sides of the same bump) -> brush_gold (label stays brown = printed
   brown, brushed gold by hand like her band; a new key `brush_gold` on the groom part).
2. the skin speck just below, at (-1.0, 0.4, 36.7): the small skin component there -> brown.
Nothing else on the groom changes."""
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
J = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(J / "color_r1" / "tools"))
import rv  # noqa: E402
g = dict(np.load(sys.argv[1])); z = np.load(sys.argv[2]); lb = z["l"].astype(np.int64).copy(); lb[z["brush_gold"].astype(bool)] = 6; lg = g["l"].astype(np.int64).copy()
Vg = g["v"].astype(np.float64); Fg = g["f"].astype(np.int64); ng = len(Fg); T = Vg[Fg]; Cg = T.mean(1); A = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
V = np.vstack([g["v"], z["v"]]).astype(np.float32); F = np.vstack([Fg, z["f"].astype(np.int64) + len(g["v"])]); L = np.concatenate([lg, lb]); k = rv.Look(V, F, L)
c = np.array([-0.5, -1.5, 40.0]); half = 6.0; W = 1800; mm = W / (2 * half); hit = np.zeros(ng, bool)
for yaw, el in ((30, 0), (30, 20), (30, -20), (45, 10), (60, 0), (60, 20)):
    ids, cam = k.ids(c, half, yaw, el, W); ok = ids >= 0; lab = np.where(ok, L[np.maximum(ids, 0)], -1); isg = ok & (ids < ng)
    gold = (lab == 6) & ~isg
    big = ndi.label(gold)[0]; big = big == (np.bincount(big[big > 0]).argmax() if big.any() else -1)          # her chest band
    closed = ndi.binary_fill_holes(ndi.binary_closing(np.pad(big, 60), iterations=int(0.9 * mm)))[60:-60, 60:-60]
    inner = ndi.binary_erosion(closed, iterations=int(0.25 * mm))                                              # not the band's outer edge
    m = isg & (lab == 3) & inner
    cc, n = ndi.label(isg & (lab == 3) & closed)                                                             # whole pieces that reach the inside
    keep = np.isin(cc, np.unique(cc[m])) & (cc > 0)
    f = np.unique(ids[keep]); hit[f] = True; print(f"yaw {yaw} el {el}: {keep.sum() / mm / mm:.2f} mm2 on screen, {len(f)} faces")
seen = hit.copy(); t = cKDTree(Cg[seen]); near = np.zeros(ng, bool); cand = np.flatnonzero((lg == 3) & (np.linalg.norm(Cg - Cg[seen].mean(0), axis=1) < 6))
d, _ = t.query(Cg[cand]); near[cand[d < 0.25]] = True
# only faces close to her gold band (inside or just under it): never his kurta beside the band
tb = cKDTree(z["v"][z["f"]].mean(1)[z["brush_gold"].astype(bool)]); db, _ = tb.query(Cg[near]); nf = np.flatnonzero(near); near[nf[db > 0.8]] = False
print("streak: seen", round(A[seen].sum(), 2), "mm2 ->", round(A[near].sum(), 2), "mm2 with the unseen sides,", near.sum(), "faces, centre", Cg[near].mean(0).round(1))
# speck
e = np.sort(np.vstack([Fg[:, [0, 1]], Fg[:, [1, 2]], Fg[:, [2, 0]]]), 1); kk = e[:, 0] * (len(Vg) + 1) + e[:, 1]; fi = np.tile(np.arange(ng), 3); o = np.argsort(kk, kind="stable"); kk, fi = kk[o], fi[o]; q = kk[1:] == kk[:-1]; a_, b_ = fi[:-1][q], fi[1:][q]
s = lg[a_] == lg[b_]; n, comp = connected_components(coo_matrix((np.ones(s.sum()), (a_[s], b_[s])), shape=(ng, ng)), directed=False); ar = np.bincount(comp, A)
l2 = g["l"].copy(); P = np.array([-1.0, 0.4, 36.7]); spk = np.zeros(ng, bool)
# the speck is the visible tip of a bigger, hidden skin piece (35 mm2 between the two parts): only what the camera
# sees of it in small screen pieces (< 1 mm2) within 2.5 mm of the point turns brown
for yaw, el in ((0, 0), (30, 0), (30, 20), (30, -20), (45, 10), (60, 0), (60, 20)):
    ids, cam = k.ids(P, 4.0, yaw, el, 1600); mm2 = (1600 / 8.0) ** 2; ok = ids >= 0; isg = ok & (ids < ng); lab = np.where(ok, L[np.maximum(ids, 0)], -1)
    cc, n = ndi.label(isg & (lab == 0))
    for i in range(1, n + 1):
        m = cc == i; f = np.unique(ids[m])
        if m.sum() / mm2 < 1.0 and np.linalg.norm(Cg[f].mean(0) - P) < 2.5: spk[f] = True
big = np.unique(comp[spk]) if spk.any() else []
l2[spk] = 3; print("skin speck -> brown: seen faces", int(spk.sum()), round(A[spk].sum(), 3), "mm2 at", Cg[spk].mean(0).round(1) if spk.any() else None, "| its component(s)", [round(float(ar[i]), 1) for i in big], "mm2 stay skin elsewhere (hidden)")
g["l"] = l2; g["brush_gold"] = near; np.savez(sys.argv[3], **g); print("wrote", sys.argv[3], "label changes", int((l2 != lg).sum()), "faces; brush_gold", int(near.sum()))
