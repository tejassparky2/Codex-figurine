"""Family 70th round 14 (Opus, all-angle review): the boy's hair at the BACK of his head ends higher than the sculpted
locks and with jagged teeth (seen at 135/180/-135; the sculpt has strand grooves down to about ear level, the nape is
smooth).  Trace to geometry: a face is hair where the surface around it is ROUGH (sculpted strand grooves: normals
within 0.5 mm disagree), skin where it is smooth.  Threshold from the two known populations in the zone (faces deep
inside the current hair vs deep inside the current skin), then a mm-isotropic smoothing of the new edge.
usage: python boy_back_hair.py in.npz out.npz
"""
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import meshops  # noqa: E402
from regularize_labels import smooth_mm, despeck  # noqa: E402

SKIN, BLACK, BOY = 0, 1, 5
R_ROUGH = 0.5

src, dst = sys.argv[1], sys.argv[2]
z = np.load(src)
V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
L = np.asarray(z["l"]).astype(np.int64)
person = np.load(H.parent / "color" / "person.npy").astype(int)[np.asarray(z["parent"])]
c = V[F].mean(1)
nrm, area = meshops.face_normals_areas(V, F)
boy = person == BOY
head = boy & (c[:, 2] > 74.0)
yc = np.median(c[head, 1])
# back of the head: behind the head centre, and not the face / ears' front
zone = head & (c[:, 1] > yc + 1.0) & np.isin(L, [SKIN, BLACK])
idx = np.flatnonzero(zone)
tree = cKDTree(c[idx])
nb = tree.query_ball_point(c[idx], R_ROUGH)
rough = np.array([1.0 - np.abs(nrm[idx[j]] @ nrm[idx[i]]).mean() if len(j) > 3 else 0.0
                  for i, j in enumerate(nb)])
# known populations: faces >= 1.5 mm inside the current hair / skin
lab = L[idx]
d_other = np.full(len(idx), np.inf)
for a_, b_ in ((BLACK, SKIN), (SKIN, BLACK)):
    src_pts = c[idx][lab == b_]
    if len(src_pts):
        dd, _ = cKDTree(src_pts).query(c[idx][lab == a_])
        d_other[lab == a_] = dd
hair_r = rough[(lab == BLACK) & (d_other > 1.5)]
skin_r = rough[(lab == SKIN) & (d_other > 1.5)]
thr = (np.median(hair_r) + np.median(skin_r)) / 2
print(f"roughness: hair median {np.median(hair_r):.4f}, skin median {np.median(skin_r):.4f}, threshold {thr:.4f}")
# v2 (v1 striped the hair: smooth lock tops read as skin).  Only ADD hair: the rough set, closed by R_CLOSE (gaps
# between grooves filled), connected to and within EXTEND mm of the current hair; never remove black.
R_CLOSE, EXTEND = 1.2, 4.0
pts = c[idx]
rough_mask = rough > thr
dr, _ = cKDTree(pts[rough_mask]).query(pts) if rough_mask.any() else (np.full(len(idx), np.inf), None)
dil = dr <= R_CLOSE
de, _ = cKDTree(pts[~dil]).query(pts) if (~dil).any() else (np.full(len(idx), np.inf), None)
closed = dil & (de > R_CLOSE)
dh, _ = cKDTree(pts[lab == BLACK]).query(pts)
# ears are rough too (folds) but face sideways: only surface facing BACK (+y) may become hair
add = closed & (lab == SKIN) & (dh <= EXTEND) & (nrm[idx, 1] > 0.45)
new = L.copy()
new[idx[add]] = BLACK
print(f"back of head: {int(add.sum()):,} faces skin -> black ({area[idx[add]].sum():.1f} mm2); nothing removed")
C = {}
backz = zone & (nrm[:, 1] > 0.2)
new = smooth_mm(V, F, new, 1.2, None, may_change=backz, labels_only=[SKIN, BLACK], voters=0.3, cache=C)
new = smooth_mm(V, F, new, 0.8, None, may_change=backz, labels_only=[SKIN, BLACK], voters=0.5, cache=C)
new = smooth_mm(V, F, new, 0.3, None, may_change=backz, labels_only=[SKIN, BLACK], cache=C)
new = despeck(V, F, new, 1.0, None, cache=C, may_change=zone, labels_only=[SKIN, BLACK])
d = {k: z[k] for k in z.files}
d["l"] = new.astype(z["l"].dtype)
np.savez(dst, **d)
print(f"wrote {dst}: {int((new != L).sum()):,} faces changed in total")
