"""r1i i9: image-right moustache end = 2D front-view mirror of the clean image-left end (owner 2026-12-10: "Still color
jagged just follow opposite side"). Head frame (a right, b up, n out). Front silhouette of the left moustache black (only
faces seen from the front: z-buffer test) -> mirrored a' = 2 a_c - a -> smoothed -> SDF; conforming cut on the right end
with that SDF; faces seen from the front in the right-end region take the mirrored label. usage: i9_mirror2d.py in out"""
import sys, json, os
from pathlib import Path
HE = Path(__file__).resolve().parent
sys.path.insert(0, str(HE.parent / "color_r1"))
import numpy as np, job  # noqa
sys.path.insert(0, str(job.H.parent.parent.parent))
from pipeline import conforming_cut as CC  # noqa
from scipy import ndimage as ndi
src, dst = sys.argv[1], sys.argv[2]
PPM = float(os.environ.get("PPM", "40")); SIG = float(os.environ.get("SIG", "0.12")); RAD = float(os.environ.get("RAD", "5.0"))
INW = float(os.environ.get("INW", "3.5")); BLO = float(os.environ.get("BLO", "3.0")); ZT = float(os.environ.get("ZT", "0.2"))
z = dict(np.load(src)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); K = z["kind"].astype(np.int64)
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]
SC = job.s0()["scale"]; mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]
mL = np.array(mi["mouth"]["left_uv"]) * SC; mR = np.array(mi["mouth"]["right_uv"]) * SC; ac = 0.5 * (mL[0] + mR[0])
a0, a1 = mL[0] - 7, mR[0] + 7; b0, b1 = min(mL[1], mR[1]) - 6, max(mL[1], mR[1]) + 8
W = int((a1 - a0) * PPM) + 1; H = int((b1 - b0) * PPM) + 1


def abn(P):
    q = P - o; return q @ eu, q @ ev, q @ en


def pix(a, b):
    return np.round((a - a0) * PPM).astype(int), np.round((b1 - b) * PPM).astype(int)


C = V[F].mean(1); ca, cb, cn_ = abn(C)
Nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fdot = (Nf @ en) / (np.linalg.norm(Nf, axis=1) + 1e-12)
win = (ca > a0) & (ca < a1) & (cb > b0) & (cb < b1)
# z-buffer from vertices + centroids of window faces (dense mesh: ~0.03-0.1 mm faces)
idx = np.flatnonzero(win); px, py = pix(ca[idx], cb[idx])
zb = np.full((H, W), -1e9); np.maximum.at(zb, (py, px), cn_[idx]); zb = ndi.grey_dilation(zb, size=3)
vis = np.zeros(len(F), bool); vis[idx] = cn_[idx] >= zb[py, px] - ZT
# left silhouette of the moustache black (seen faces only)
m = np.zeros((H, W), bool); sel = idx[(L[idx] == 1) & (K[idx] == 3) & (ca[idx] < ac) & vis[idx]]
sx, sy = pix(ca[sel], cb[sel]); m[sy, sx] = True
m = ndi.binary_closing(ndi.binary_dilation(m, iterations=1), iterations=3)
m = ndi.binary_fill_holes(m)
cols = np.round((2 * ac - (a0 + np.arange(W) / PPM) - a0) * PPM).astype(int)
mm = np.zeros_like(m); okc = (cols >= 0) & (cols < W); mm[:, okc] = m[:, cols[okc]]
g = ndi.gaussian_filter(mm.astype(float), SIG * PPM) > 0.5
sdf = (ndi.distance_transform_edt(~g) - ndi.distance_transform_edt(g)) / PPM   # <0 inside


def sample(a, b):
    x = (a - a0) * PPM; y = (b1 - b) * PPM
    return ndi.map_coordinates(sdf, [y, x], order=1, mode="nearest")


def rreg(a, b):
    return (np.hypot(a - mR[0], b - mR[1]) < RAD) & (a - mR[0] > -INW) & (b > mR[1] - BLO)


va, vb, vn = abn(V)
# vertex visibility: vertex of a visible face
vv = np.zeros(len(V), bool); vv[F[vis].ravel()] = True
act = rreg(va, vb) & vv
s = np.full(len(V), np.nan); s[act] = sample(va[act], vb[act])
fk = [k for k in z if k not in ("v", "f") and np.ndim(z[k]) >= 1 and len(z[k]) == len(F)]
z["_vis"] = vis
V2, F2, arrs, ncut = CC.split(V, F, s, [z[k] for k in fk] + [vis])
for k, arr in zip(fk, arrs[:len(fk)]): z[k] = arr
vis2 = arrs[-1].astype(bool); z.pop("_vis")
L2 = z["l"].astype(np.int64); K2 = z["kind"].astype(np.int64)
s2 = np.zeros(len(V2)); s2[:len(V)] = np.where(np.isfinite(s), s, 0.0)
fin = np.zeros(len(V2), bool); fin[:len(V)] = np.isfinite(s); fin[len(V):] = True
C2 = V2[F2].mean(1); a2, b2, _ = abn(C2)
fm = s2[F2].mean(1); ok = fin[F2].all(1) & rreg(a2, b2) & vis2
mine = (L2 == 0) | ((L2 == 1) & (K2 == 3))
tob = ok & mine & (fm < 0) & (L2 == 0); tos = ok & mine & (fm > 0) & (L2 == 1)
# keep the designed LOWER edge: to-skin only above the mirrored shape's centre line, or beyond its end (empty column)
rows = np.arange(H)[:, None]; cntc = g.sum(0); midr = np.where(cntc > 0, (g * rows).sum(0) / np.maximum(cntc, 1), -1)
mid_b = b1 - midr / PPM
xi = np.clip(np.round((a2 - a0) * PPM).astype(int), 0, W - 1)
tos &= (cntc[xi] == 0) | (b2 > mid_b[xi])
A2 = 0.5 * np.linalg.norm(np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]]), axis=1)
L2[tob] = 1; K2[tob] = 3; L2[tos] = 0; K2[tos] = 0
z["l"] = L2.astype(z["l"].dtype); z["kind"] = K2.astype(z["kind"].dtype); z["v"] = V2.astype(z["v"].dtype); z["f"] = F2.astype(z["f"].dtype)
np.savez_compressed(dst, **z)
from PIL import Image
dbg = np.zeros((H, W, 3), np.uint8); dbg[m] = (90, 90, 90); dbg[g] = (200, 30, 30); Image.fromarray(dbg).save(HE / "work/i9_mirror.png")
print(json.dumps({"cut_faces": int(ncut), "faces": int(len(F2)), "to_black_mm2": round(float(A2[tob].sum()), 3), "to_skin_mm2": round(float(A2[tos].sum()), 3)}))
# fill small skin islands fully enclosed by moustache black near the right end (hidden strand grooves)
sys.path.insert(0, str(job.H / "tools"))
import meshops  # noqa
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = dict(np.load(dst)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); K = z["kind"].astype(np.int64)
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
fa, fb, _ = meshops.face_adjacency(F, len(V)); s_ = L[fa] == L[fb]
n, c = connected_components(coo_matrix((np.ones(s_.sum()), (fa[s_], fb[s_])), shape=(len(F),) * 2), directed=False)
ca_ = np.bincount(c, A, n); cl = np.zeros(n, np.int64); cl[c] = L
d = ~s_; nbr_ok = np.ones(n, bool)   # component's neighbours all moustache black?
for x, y in ((fa[d], fb[d]), (fb[d], fa[d])):
    bad = ~((L[y] == 1) & (K[y] == 3)); np.logical_and.at(nbr_ok, c[x], ~bad)
C = V[F].mean(1); a_, b_, _ = abn(C)
inr = np.zeros(n, bool); np.logical_or.at(inr, c, rreg(a_, b_) | (np.hypot(a_ - mL[0], b_ - mL[1]) < RAD))
fill = (cl == 0) & (ca_ < float(os.environ.get("ISL", "1.0"))) & nbr_ok & inr
ff = fill[c]; L[ff] = 1; K[ff] = 3
z["l"] = L.astype(z["l"].dtype); z["kind"] = K.astype(z["kind"].dtype); np.savez_compressed(dst, **z)
print(json.dumps({"islands_filled": int(fill.sum()), "mm2": round(float(A[ff].sum()), 3)}))
