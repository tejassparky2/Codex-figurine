"""k3_notch_cut.py IN.npz OUT.npz : r8k, close the V notch on her right brow top (picked in k1_notch.py: long skin slivers left by the r8j pad cut).
In the front id buffer (scripts/qa_az render.ortho, yaw 0 elev 7, 400 px/mm round the notch) the black top edge is read per column; the notch = the
columns where the edge dips > DIP mm under a median-filtered edge; target = the straight line between the notch shoulders.  The field (target height
- vertex height in that view) is cut into the triangles (pipeline.conforming_cut.split) for front faces (within DEEP mm of the visible surface) in the
notch columns only, and skin below the line -> black.  Nothing else changes."""
import sys, os, numpy as np
from scipy import ndimage as ndi
R = "C:/Users/tejas/Documents/figurines"; sys.path[:0] = [R, R + "/scripts"]
from qa_az import render as RD
from pipeline.conforming_cut import split
C0 = np.array([float(x) for x in os.environ.get("C", "-37.22,-41.72,124.06").split(",")]); HW = float(os.environ.get("HW", 1.2)); PPM = int(os.environ.get("PPM", 300)); DIP = float(os.environ.get("DIP", 0.02)); DEEP = 0.3
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16).copy(); n0 = len(F)
ex = [k for k in z.files if k not in ("v", "f", "l") and z[k].shape[:1] == (n0,)]; EX = [z[k] for k in ex]
ids, fr = RD.ortho(RD.EmbreeIds(V, F), None, RD.view_dir(float(os.environ.get("YAW", 0)), 7), C0, HW, HW, PPM); ok = ids >= 0; lab = np.where(ok, L[np.clip(ids, 0, None)], -1)
H, W = lab.shape; blk = lab == 1
top = np.full(W, np.nan)
for x in range(W):
    col = np.flatnonzero(blk[:, x])
    if len(col): top[x] = HW - (col.min() + 0.5) / PPM                       # mm, up = +
md = ndi.median_filter(np.nan_to_num(top, nan=np.nanmin(top)), int(0.25 * PPM) | 1); dip = md - top
nc = np.flatnonzero(dip > DIP)
if not len(nc): print("no notch found"); sys.exit(1)
lab_, n = ndi.label(dip > DIP); k = lab_[nc[np.argmax(dip[nc])]]; cols = np.flatnonzero(lab_ == k); a, b = max(cols.min() - 3, 0), min(cols.max() + 3, W - 1)
print(f"notch columns {cols.min()}..{cols.max()} ({len(cols) / PPM:.3f} mm wide), max dip {dip[cols].max():.3f} mm; shoulders {top[a]:.3f} / {top[b]:.3f} mm")
xs = np.arange(W); tgt = np.where(np.isfinite(top), top, md); tgt[a:b + 1] = np.interp(xs[a:b + 1], [a, b], [top[a], top[b]])   # the line only across the notch, the edge as it is elsewhere
dep = np.where(ok, 0.0, np.nan)
hit = np.zeros((H, W)); C = V[F].mean(1)
dmap = np.full((H, W), np.nan); dmap[ok] = ((C[ids[ok]] - C0) @ fr["d"])
def field(X):
    xy = RD.project(fr, X); xi = np.clip(np.round(xy[:, 0]).astype(int), 0, W - 1); yi = np.clip(np.round(xy[:, 1]).astype(int), 0, H - 1)
    vv = HW - (xy[:, 1] + 0.5) / PPM; t = np.interp(xy[:, 0], xs, tgt) - vv
    inside = (xy[:, 0] >= 0) & (xy[:, 0] < W) & (xy[:, 1] >= 0) & (xy[:, 1] < H)
    front = (X - C0) @ fr["d"] <= np.nan_to_num(dmap[yi, xi], nan=-99) + DEEP
    t[~(inside & front)] = np.nan; t[np.abs(t) > 0.6] = np.nan; return t
sv = field(V); V2, F2, A, *_ = split(V, F, sv, [L] + EX); L2 = A[0].copy(); EX = list(A[1:])
C2 = V2[F2].mean(1); t = field(C2); ar = np.linalg.norm(np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]]), axis=1) / 2
xc = RD.project(fr, C2)[:, 0]; w = (t > 0) & (L2 == 0) & (xc >= a - 2) & (xc <= b + 2); L2[w] = 1; print(f"skin -> black {ar[w].sum():.5f} mm2 ({int(w.sum())} faces); faces {n0} -> {len(F2)}")
out = {"v": V2, "f": F2.astype(np.int32), "l": L2}; out.update(dict(zip(ex, EX)))
for k in z.files:
    if k not in out: out[k] = z[k]
np.savez(sys.argv[2], **out)
