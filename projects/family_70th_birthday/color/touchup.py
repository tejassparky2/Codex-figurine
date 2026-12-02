"""Family 70th: face touch-ups after the Pixar eyes (owner's Pixar prints: solid dark brows).
  - mom and girl: any black that is not the designed eye (iris / lash from views/eye_cls.npy) -> dark brown (their
    brows follow their hair);
  - grandpa and grandma: brows (silver islands ringed by skin, just above each eye) -> black (art: near-black brows;
    black is already on their heads for the glasses).
usage: python touchup.py whole/cs_e.npz whole/final.npz
"""
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops  # noqa: E402
import eyes_pixar as E  # noqa: E402

SKIN, BLACK, SILVER, BROWN = 0, 1, 4, 5
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
z = np.load(src); V, F = z["v"], z["f"].astype(np.int64); L = np.asarray(z["l"]).astype(int).copy()
par = np.asarray(z["parent"]).astype(np.int64)
person = np.load(H / "person.npy")[par]
c = V[F].mean(1)
cls = np.load(H / "views" / "eye_cls.npy")
col = np.floor((c[:, 0] - E.X0) * E.PPM).astype(int); row = np.floor((E.Z1 - c[:, 2]) * E.PPM).astype(int)
inmap = (col >= 0) & (col < cls.shape[1]) & (row >= 0) & (row < cls.shape[0])
designed_black = np.zeros(len(F), bool)
designed_black[inmap] = cls[row[inmap], col[inmap]] == BLACK
designed_black &= c[:, 1] < -5                       # front of the face only
# faces round the eyes that the front camera does not see head-on (eyeball sides, lids) keep texture colours and
# read as torn whites: give every front-facing face in an eye window the design colour at its position
import face_design as FD  # noqa: E402
D = np.load(H / "views" / "face_cls.npy")
Jf = np.load(H / "views" / "face_ids.npy")
seen = np.zeros(int(max(par.max(), Jf.max())) + 1, bool); seen[Jf[Jf >= 0]] = True
nrm_f, _ = meshops.face_normals_areas(V, F)
colf = np.floor((c[:, 0] - FD.FX0) * FD.PPM).astype(int); rowf = np.floor((FD.FZ1 - c[:, 2]) * FD.PPM).astype(int)
inm2 = (colf >= 0) & (colf < D.shape[1]) & (rowf >= 0) & (rowf < D.shape[0])
win = np.zeros(len(F), bool)
for _nm, (ex, ez), (hx, hz), _ in E.EYES:
    win |= (np.abs(c[:, 0] - ex) < hx + 0.6) & (np.abs(c[:, 2] - ez) < hz + 0.6)
zp = np.load(H / "printable.npz"); cp_ = zp["v"][zp["f"].astype(np.int64)].mean(1)
dv = np.full(len(F), -1); dv[inm2] = D[rowf[inm2], colf[inm2]]
jv = np.full(len(F), -1); jv[inm2] = Jf[rowf[inm2], colf[inm2]]
front_y = np.where(jv >= 0, cp_[np.maximum(jv, 0), 1], -1e9)
behind_frame = c[:, 1] > front_y + 1.0            # a glasses frame (2-5 mm proud) is what the camera sees there
m = win & inm2 & (nrm_f[:, 1] < -0.2) & (dv >= 0) & ~behind_frame
print(f"eye-window faces -> design colour (incl. sub-faces under the lids): {(L[m] != dv[m]).sum()} changed"); L[m] = dv[m]
lidblk = win & inm2 & (L == 1) & (dv != 1) & (dv >= 0) & (c[:, 1] <= front_y + 1.5) & (nrm_f[:, 1] < 0.3)
# black on lids/creases the eye design does not draw - FRONT surface only (an x/z window alone reached the back hair)
print(f"black in eye windows where the design is not black -> skin: {lidblk.sum()} faces"); L[lidblk] = 0
side = win & (L == 2) & (nrm_f[:, 1] >= -0.2) & ~behind_frame          # eyeball sides at the corners: white wedges
print(f"white on eyeball sides at the corners -> skin: {side.sum()} faces"); L[side] = 0
# (owner 2026-12-01: mom's and the girl's hair print black, so their brows stay black too)

_, area = meshops.face_normals_areas(V, F)
fa, fb, _ = meshops.face_adjacency(F, len(V))
sel = np.isin(person, [0, 1]) & (L == SILVER)
same = sel[fa] & sel[fb]
n, cc = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))),
                             directed=False)
ca = np.bincount(cc, weights=area, minlength=n)
d = L[fa] != L[fb]
skin_b = np.bincount(np.r_[cc[fa[d & sel[fa]]], cc[fb[d & sel[fb]]]],
                     weights=np.r_[(L[fb[d & sel[fa]]] == SKIN).astype(float), (L[fa[d & sel[fb]]] == SKIN).astype(float)],
                     minlength=n)
all_b = np.bincount(np.r_[cc[fa[d & sel[fa]]], cc[fb[d & sel[fb]]]], minlength=n).astype(float)
cz = np.bincount(cc, weights=c[:, 2] * area, minlength=n) / np.maximum(ca, 1e-9)
cx = np.bincount(cc, weights=c[:, 0] * area, minlength=n) / np.maximum(ca, 1e-9)
brows = []
for name, (ex, ez), (hx, hz), _ in E.EYES:
    if not name.startswith(("grandpa", "grandma")):
        continue
    ok = (ca > 3) & (ca < 80) & (skin_b > 0.8 * np.maximum(all_b, 1)) & (np.abs(cx - ex) < hx + 1) & (cz > ez + 2) & (cz < ez + 10)
    for k in np.flatnonzero(ok):
        brows.append(k); print(f"  {name}: brow {ca[k]:.1f} mm2 at ({cx[k]:.1f}, {cz[k]:.1f}) -> black")
L[np.isin(cc, brows) & sel] = BLACK
np.savez(dst, v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par)
np.save(dst.with_name(dst.stem + "_l.npy"), L)
print("wrote", dst)
