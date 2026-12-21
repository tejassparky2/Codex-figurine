"""v8_walls.py IN.npz OUT.npz : the steep SIDE WALLS of a black sculpted piece (brow pad top/bottom, lash-ridge teeth) take the piece's
colour (FACE_LESSONS: brows = the whole sculpted pad; the owner's r8e circle "brow top edge" was exactly this pale rim).  In the brow and
eye boxes: skin faces that touch black (edge-adjacent), are steep to the eye view (|n . d| < WALL_COS) and stand ABOVE the surrounding
skin (relief > 0, measured as height over a 0.8 mm neighbourhood plane along d) turn black; repeated up to 0.45 mm from the start."""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16).copy()
W = __import__("pathlib").Path(sys.argv[1]).parent
WALL_COS = 0.75; MAXD = 0.6
d = np.mean([np.load(W / f"eyemask_{k}.npz")["d"] for k in "RL"], 0); d /= np.linalg.norm(d)
BOXES = [(-44, -30, -52, -30, 122.0, 128.5), (-32, -20, -50, -28, 124.5, 132.0),     # brows R, L
         (-42, -32, -46, -30, 118.0, 118.0001), (-30, -20, -44, -28, 120.5, 120.5001)]     # eyes R, L: OFF (the eye cut handles the lash; wall growth made spikes)
C = V[F].mean(1)
inb = np.zeros(len(F), bool)
for x0, x1, y0, y1, z0, z1 in BOXES:
    inb |= (C[:, 0] > x0) & (C[:, 0] < x1) & (C[:, 1] > y0) & (C[:, 1] < y1) & (C[:, 2] > z0) & (C[:, 2] < z1)
idx = np.flatnonzero(inb); sub = F[idx]
n = np.cross(V[sub[:, 1]] - V[sub[:, 0]], V[sub[:, 2]] - V[sub[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
steep = np.abs(n @ d) < WALL_COS
# height over the local surface along -d (view looks along d, so "towards the viewer" = -d)
Cs = C[idx]; T = cKDTree(Cs); h = -(Cs @ d)
nb = T.query_ball_point(Cs, 0.8, workers=-1)
base = np.array([np.percentile(h[j], 30) for j in nb])
raised = (h - base) > 0.05
# edge adjacency inside the box
e = np.concatenate([sub[:, [0, 1]], sub[:, [1, 2]], sub[:, [2, 0]]]); e.sort(1); fi = np.tile(np.arange(len(idx)), 3)
k = e[:, 0] * len(V) + e[:, 1]; o = np.argsort(k, kind="stable"); ks = k[o]; m = np.flatnonzero(ks[1:] == ks[:-1])
a, b = fi[o][m], fi[o][m + 1]
lab = L[idx].copy(); start = lab == 1; seeds = Cs[start]
dist0 = cKDTree(seeds).query(Cs, workers=-1)[0] if len(seeds) else np.full(len(idx), 9.0)
cand = (lab == 0) & steep & raised & (dist0 <= MAXD)
# eyes: never below the opening (no black on the lower lid, E8): per eye, faces must project ABOVE the opening's top in that eye view
for nm, bi in (("R", 2), ("L", 3)):
    x0, x1, y0, y1, z0, z1 = BOXES[bi]
    ine = (Cs[:, 0] > x0) & (Cs[:, 0] < x1) & (Cs[:, 1] > y0) & (Cs[:, 1] < y1) & (Cs[:, 2] > z0) & (Cs[:, 2] < z1)
    mk = np.load(W / f"eyemask_{nm}.npz"); op = mk["op"]; ppm = float(mk["ppm"]); hw = float(mk["hw"])
    rel = Cs[ine] - mk["c"]; px_ = np.clip(((rel @ mk["s"] + hw) * ppm).astype(int), 0, op.shape[1] - 1); py_ = np.clip(((hw - rel @ mk["u"]) * ppm).astype(int), 0, op.shape[0] - 1)
    rows = np.where(op.any(0), op.argmax(0), -1)
    ys, xs = np.nonzero(op); mid = ys.mean()
    lim = np.where(rows >= 0, rows, mid)
    ok = py_ < lim[px_]
    sub_i = np.flatnonzero(ine); cand[sub_i[~ok]] = False
grown = 0
for it in range(40):
    blk = lab == 1
    touch = np.zeros(len(idx), bool); touch[a[blk[b]]] = True; touch[b[blk[a]]] = True
    new = cand & touch & ~blk
    if not new.any(): break
    lab[new] = 1; grown += int(new.sum())
L[idx] = lab
print(json.dumps(dict(faces_in_boxes=len(idx), walls_to_black=grown)))
z["l"] = L
np.savez(sys.argv[2], **z)
