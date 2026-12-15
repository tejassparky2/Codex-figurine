"""r3b bride step 2 (labels only).
  E2 each eye: white pieces (in a 2.8 mm ball) not joined to the eye's main white -> skin (the crumbs left BELOW the
     lower-lid ledge on the lid's front face after b1).
  B2 hand-end bangle (art: the stack starts with a GOLD ring at the hand; the model's ring has gold only on its top,
     the rest skin since r1): flood from that ring's gold faces over skin faces inside the ring's own axial range
     (t of its gold faces, stack axis from b1), at most RMAX mm from the gold -> gold (brush_gold, printed purple).
usage: b2_bride.py IN.npz FRAMES OUT.npz"""
import sys, os, json
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "projects/couple_gown_sherwani/color_r6"))
import r6  # noqa: E402

RMAX = float(os.environ.get("RMAX", 4.0)); T0 = float(os.environ.get("T0", 6.5))
z = dict(np.load(sys.argv[1])); fr = json.load(open(sys.argv[2]))["bride"]
V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].copy(); brush = z["brush_gold"].astype(bool).copy()
C = V[F].mean(1); N, A = r6.normals(V, F); fa, fb = r6.adjacency(F); rep = {}
# E2
for k, e in enumerate((fr["eye_l_3d"], fr["eye_r_3d"])):
    sel = (np.linalg.norm(C - np.array(e), axis=1) < 2.8) & (L == 2)
    same = sel[fa] & sel[fb]
    g = coo_matrix((np.ones(same.sum(), bool), (fa[same], fb[same])), shape=(len(F), len(F)))
    n, comp = connected_components(g, directed=False)
    ar = np.bincount(comp[sel], A[sel], n)
    main = np.argmax(ar)
    drop = sel & (comp != main)
    L[drop] = 0
    rep[f"E2_eye{k}_white_pieces_to_skin_mm2"] = round(float(A[drop].sum()), 4)
    rep[f"E2_eye{k}_main_white_mm2"] = round(float(ar[main]), 3)
# B2
if os.environ.get("B2", "1") == "0":
    z["l"] = L; z["brush_gold"] = brush; np.savez(sys.argv[3], **z); json.dump(rep, open(sys.argv[3] + ".json", "w"), indent=1); print(json.dumps(rep)); sys.exit(0)
WR = np.array((-5.0, -20.0, 24.0)); ball = np.linalg.norm(C - WR, axis=1) < 11
bang = ball & brush & (L == 4)
Nb = N[bang]; w, U = np.linalg.eigh((Nb * A[bang, None]).T @ Nb); ax = U[:, 0]
if ax @ np.array([-0.555, 0.694, 0.459]) < 0:
    ax = -ax
t = C @ ax
seed = bang & (t > T0)
ts = t[seed]; lo, hi = np.percentile(ts, 1) - 0.1, np.percentile(ts, 99) + 0.1
dseed, _ = cKDTree(C[seed]).query(C, distance_upper_bound=RMAX)
okf = (L == 0) & (t > lo) & (t < hi) & np.isfinite(dseed)
cur = seed.copy(); got = np.zeros(len(F), bool)
for _ in range(400):
    m1 = cur[fa] & okf[fb] & ~got[fb]; m2 = cur[fb] & okf[fa] & ~got[fa]
    new = np.zeros(len(F), bool); new[fb[m1]] = True; new[fa[m2]] = True
    if not new.any():
        break
    got |= new; cur = new
L[got] = 4; brush[got] = True
rep["B2_ring"] = dict(axis=np.round(ax, 3).tolist(), t_range=[round(float(lo), 2), round(float(hi), 2)],
                      seed_mm2=round(float(A[seed].sum()), 3), skin_to_gold_mm2=round(float(A[got].sum()), 3))
z["l"] = L; z["brush_gold"] = brush
np.savez(sys.argv[3], **z)
json.dump(rep, open(sys.argv[3] + ".json", "w"), indent=1)
print(json.dumps(rep))
