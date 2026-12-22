"""FAILED IDEA KEPT FOR THE NUMBERS + two live fixes. Groom's beard + moustache from the SCULPT (playbook 2026-11-21: hairlines from shape, rough -> black, smooth -> skin).
The texture leaves the moustache and chin as broken blobs (light grooves); the sculpt carries fine grooves wherever the
beard is.  Roughness per face = 1 - |n . mean normal within 0.5 mm|, then averaged over 0.8 mm.  Threshold from the
faces the texture already calls beard (cheeks) vs skin (cheeks/upper lip).  Applied in the lower face only.
Also: collar band all purple (the texture gave a gold border on one half only), earring box keeps hair black.
in: labels.npy -> out: labels_b.npy
"""
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts"))
import meshops  # noqa: E402

H = Path(__file__).resolve().parent
z = np.load(H / "printable.npz")
V, F = z["v"], z["f"].astype(np.int64)
lab = np.load(H / "labels.npy").astype(int)
P = np.load(H / "person.npy").astype(int)
nrm, area = meshops.face_normals_areas(V, F)
c = V[F].mean(1)
x, y, zz = c.T
SKIN, BLACK, WHITE, GOLD, PURPLE = range(5)
reg = (P == 1) & (x > 17) & (x < 51) & (zz > 98.5) & (zz < 113.5) & (y < -2)
idx = np.flatnonzero(reg)
t = cKDTree(c[idx])
nb = t.query_ball_point(c[idx], 0.5, workers=-1)
rough = np.zeros(len(idx))
for i, js in enumerate(nb):
    m = (nrm[idx[js]] * area[idx[js], None]).sum(0)
    m /= np.linalg.norm(m) + 1e-12
    rough[i] = 1 - abs(nrm[idx[i]] @ m)
nb2 = t.query_ball_point(c[idx], 0.8, workers=-1)
r2 = np.array([rough[js].mean() for js in nb2])
beard0 = lab[idx] == BLACK
skin0 = lab[idx] == SKIN
thr = 0.5 * (np.median(r2[beard0]) + np.median(r2[skin0]))
print(f"roughness: beard median {np.median(r2[beard0]):.4f}, skin median {np.median(r2[skin0]):.4f}, threshold {thr:.4f}")
new = lab.copy()
cand = np.isin(lab[idx], [SKIN, BLACK])
# NOT APPLIED (2026-12-03): roughness does not separate them (beard 0.076 vs skin 0.063) -> patchy beard and a black
# mouth line.  The beard is drawn in 2-D instead (beard2d.py).  Kept only to print the measurement.
print(f"beard: {area[idx][(lab[idx] != new[idx])].sum():.1f} mm2 changed "
      f"(+black {area[idx][(new[idx] == BLACK) & (lab[idx] != BLACK)].sum():.1f}, "
      f"+skin {area[idx][(new[idx] == SKIN) & (lab[idx] != SKIN)].sum():.1f})")
col = (P == 1) & (lab == GOLD) & (zz > 98.5)
new[col] = PURPLE
print(f"collar border -> purple: {area[col].sum():.1f} mm2")
earbox = (x > -28.5) & (x < -26.8) & (zz > 96) & (zz < 104) & (P == 0) & (new == GOLD)
tex = np.asarray(z["rgb"], float).mean(1)
hair = earbox & (tex < 60)
new[hair] = BLACK
print(f"gold sliver in her hair -> black: {area[hair].sum():.1f} mm2")
np.save(H / "labels_b.npy", new.astype(np.uint8))
