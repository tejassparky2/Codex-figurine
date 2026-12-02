"""Family 70th: the sculpt-locked face design (face_geo.py) projected onto every face the front camera sees or nearly
sees, inside the design windows.  The design vote + contour split + decal refine draw the boundaries; this pass only
fixes faces whose colour disagrees with a design region that is UNIFORM for 0.2 mm around them (so the smooth cut
boundaries are never touched): texture colours left on steep faces (lash spikes, hair-lock sides, lids, collar
edges) that were too steep to collect votes.
Skipped: faces more than 1.0 mm behind the surface the camera sees at that pixel (under a frame, behind a lock), faces
of another person than the one seen there, back-facing faces, colours the person does not own.
usage: python project_design.py whole/final.npz whole/final.npz
"""
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
sys.path.insert(0, str(H))
import meshops  # noqa: E402
import face_design as FD  # noqa: E402
from face_geo import WIN  # noqa: E402

OWN = {0: [0, 1, 2, 3, 4], 1: [0, 1, 2, 4, 6, 7], 2: [0, 1, 2, 8], 3: [0, 1, 2, 5, 9], 4: [0, 1, 2, 5, 6],
       5: [0, 1, 2, 3, 8]}
ALLOW = np.zeros((6, 10), bool)
for p_, cs_ in OWN.items():
    ALLOW[p_, cs_] = True

src, dst = sys.argv[1], sys.argv[2]
z = np.load(src)
V, F, L, par = z["v"].astype(float), z["f"].astype(np.int64), np.asarray(z["l"]).astype(int).copy(), np.asarray(z["parent"])
person_p = np.load(H / "person.npy").astype(int)
person = person_p[par]
D = np.load(H / "views" / "face_cls.npy").astype(np.int16)
J = np.load(H / "views" / "face_ids.npy")
zp = np.load(H / "printable.npz"); cp = zp["v"][zp["f"].astype(np.int64)].mean(1)
k = int(round(0.2 * FD.PPM)) | 1
uni = (ndi.minimum_filter(D, size=k) == ndi.maximum_filter(D, size=k)) & (D >= 0)
nrm, area = meshops.face_normals_areas(V, F)
c = V[F].mean(1)
col = np.floor((c[:, 0] - FD.FX0) * FD.PPM).astype(int); row = np.floor((FD.FZ1 - c[:, 2]) * FD.PPM).astype(int)
inm = (col >= 0) & (col < D.shape[1]) & (row >= 0) & (row < D.shape[0])
win = np.zeros(len(F), bool)
for p, (x0, x1, z0, z1) in WIN.items():
    win |= (person == p) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
idx = np.flatnonzero(win & inm & (nrm[:, 1] < 0.3))
r_, c_ = row[idx], col[idx]
dv = D[r_, c_].astype(int); u = uni[r_, c_]; jv = J[r_, c_]
seen_p = np.where(jv >= 0, person_p[np.maximum(jv, 0)], -1)
front_y = np.where(jv >= 0, cp[np.maximum(jv, 0), 1], -1e9)
tol = np.where(np.isin(dv, [1, 3]) & np.isin(person[idx], [0, 1, 5]), 0.3, 1.0)   # frame colour: only the frame itself
ok = u & (dv >= 0) & (seen_p == person[idx]) & (c[idx, 1] <= front_y + tol) & ALLOW[person[idx], np.maximum(dv, 0)]
sel = idx[ok]
chg = sel[L[sel] != dv[ok]]
L[sel] = dv[ok]
print(f"design projection: {len(sel)} faces checked, {len(chg)} recoloured ({area[chg].sum():.1f} mm2)")
for p in range(6):
    m = chg[person[chg] == p]
    if len(m):
        tr = {}
        for a, b in zip(z["l"][m].astype(int), L[m]):
            tr[(a, b)] = tr.get((a, b), 0) + 1
        top = sorted(tr.items(), key=lambda t: -t[1])[:4]
        print(f"  {FD.NAMES[p]:8s} {len(m):7d} faces  " + ", ".join(f"{a}->{b}: {n}" for (a, b), n in top))
np.savez(dst, v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par)
print("wrote", dst)
