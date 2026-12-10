"""A11 shoulder trim (owner: "Gold"): the raised clay edge on top of the figure's left shoulder, collar -> gold shoulder
button = GOLD (3).  PROVEN_METHODS C7: trace the sculpted border, constant width, joined at both golds, one smooth cut.
Guide = the red line the owner answered on (renders/chest_question_marked.png, chest_q.py 0.45 5 0.09) lifted to 3D
through the id buffer; crest = per sample the vertex of highest local relief (height above the mean surface within
1 mm) within 0.8 mm; band = 3D distance to the smoothed crest <= W/2 (W 0.7 mm), ends extended 0.4 mm into the golds.
usage (cwd work/): IN=figure_a11.npz OUT=figure_a11.npz a11_shoulder.py"""
import sys, os, json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(Path(__file__).parent))
import rv
from pipeline import conforming_cut as CC
from PIL import Image
WID = float(os.environ.get("WID", "0.7")); GOLD, WH = 3, 2
z = np.load(os.environ.get("IN", "figure_a11.npz"))
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
lo, hi = V.min(0), V.max(0); H = hi[2] - lo[2]; c = (lo + hi) / 2
p = c.copy(); p[2] = hi[2] - H * 0.45; p[0] += 5; half = H * 0.09
ids, cam = rv.Look(V, F, np.zeros(len(F), np.int16)).ids(p, half, 0, 0, 700)
mk = np.asarray(Image.open("renders/chest_question_marked.png").convert("RGB")).astype(int)[:, :700]
red = (mk[..., 0] > 200) & (mk[..., 1] < 60) & (mk[..., 2] < 60) & (np.arange(mk.shape[0])[:, None] > 30)
ys, xs = np.nonzero(red); fid = ids[ys, xs]; ok = fid >= 0
P = V[F[fid[ok]]].mean(1); xs = xs[ok]
dep = P[:, 1]; okd = dep < np.median(dep) + 1.5; P, xs = P[okd], xs[okd]   # edge pixels that hit the hair behind
o_ = np.argsort(xs); P = P[o_]
P = np.array([P[max(0, i - 6):i + 7].mean(0) for i in range(len(P))])
# resample the guide every 0.2 mm
seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; keep = np.r_[True, np.diff(seg) > 1e-6]; P, seg = P[keep], seg[keep]
s = np.arange(0, seg[-1], 0.2); G = np.c_[[np.interp(s, seg, P[:, k]) for k in range(3)]].T
G = np.array([G[max(0, i - 3):i + 4].mean(0) for i in range(len(G))])
# local relief of vertices near the guide
tv = cKDTree(V); near = np.unique(np.concatenate([np.asarray(x, np.int64) for x in tv.query_ball_point(G, 2.0)]))
vn = np.zeros_like(V); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
for k in range(3): np.add.at(vn, F[:, k], fn)
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
Q = V[near]; tq = cKDTree(Q); nb = tq.query_ball_point(Q, 1.0)
rel = np.array([(Q[i] - Q[j].mean(0)) @ vn[near[i]] for i, j in enumerate(nb)])
crest = []
for gpt in G:
    j = tq.query_ball_point(gpt, 0.8)
    crest.append(Q[j[int(np.argmax(rel[j]))]] if j else gpt)
C = np.array(crest); C = np.array([C[max(0, i - 4):i + 5].mean(0) for i in range(len(C))])
d0 = C[1] - C[0]; d1 = C[-1] - C[-2]
C = np.r_[[C[0] - d0 / np.linalg.norm(d0) * 0.4], C, [C[-1] + d1 / np.linalg.norm(d1) * 0.4]]


def dist_to_poly(X, C):
    best = np.full(len(X), 9.0)
    for a, b in zip(C[:-1], C[1:]):
        ab = b - a; t = np.clip(((X - a) @ ab) / max(ab @ ab, 1e-12), 0, 1); best = np.minimum(best, np.linalg.norm(X - a - t[:, None] * ab, axis=1))
    return best


vz = np.unique(np.concatenate([np.asarray(x, np.int64) for x in tv.query_ball_point(C, 1.5)]))
sv = np.full(len(V), np.nan); sv[vz] = dist_to_poly(V[vz], C) - WID / 2
V, F, arrs, _ = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
tv = cKDTree(V); vz = np.unique(np.concatenate([np.asarray(x, np.int64) for x in tv.query_ball_point(C, 1.5)]))
s_ = np.full(len(V), 9.0); s_[vz] = dist_to_poly(V[vz], C) - WID / 2
fS = s_[F].mean(1); band = (fS < 0) & (lb == WH)
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
lb[band] = GOLD; PROT[band] = True
info = dict(white_to_gold_mm2=round(float(ar[band].sum()), 3), length_mm=round(float(np.linalg.norm(np.diff(C, axis=0), axis=1).sum()), 2),
            width_mm=WID, crest_relief_median_mm=round(float(np.median([rel[tq.query_ball_point(c_, 0.05)].max() if tq.query_ball_point(c_, 0.05) else 0 for c_ in C[1:-1]])), 3))
np.savez(os.environ.get("OUT", "figure_a11.npz"), v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB, parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
Ed = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(Ed, axis=0, return_counts=True)
info["edges_not2"] = int((cnt != 2).sum()); info["faces"] = int(len(F)); json.dump(info, open("a11_shoulder.json", "w"), indent=1); print(info)
# render clay | colour, chest_question framing
L2 = lb.astype(np.int16).copy(); L2[L2 == 5] = 3
col = rv.Look(V, F, L2).shot(p, half, yaw=0, elev=0, W=700, mode="lit")[0]
clay = rv.Look(V, F, np.zeros(len(F), np.int16), hexes=["#B9B9B9"]).shot(p, half, yaw=0, elev=0, W=700, mode="lit")[0]
T = Image.new("RGB", (1400, col.size[1]), "white"); T.paste(rv.label(clay, "CLAY"), (0, 0)); T.paste(rv.label(col, "A11 gold shoulder trim"), (700, 0)); T.save("renders/a11_shoulder.png")
