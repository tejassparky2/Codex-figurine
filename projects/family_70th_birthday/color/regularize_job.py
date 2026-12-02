"""Family 70th round 13: boundary smoothing (scripts/regularize_labels.py smooth_mm: Gaussian majority in a 3D ball,
isotropic in mm; the first version used graph diffusion, which made 7 passing hairlines wavy) in these passes.
 1. (dropped) everything at R_ALL: it re-staircased exact plane / contour cuts (mom's stripes, eye highlights)
 2. head windows, skin / hair colour only (silver for the grandparents, black for the others), radius R_HAIR:
    hairlines, sideburn strands, skin holes in hair, hair specks on arms and shoulders; brows are protected (a band
    above each drawn eye) so they keep their shape
 3. mouth boxes, skin / white only, radius R_TEETH: ragged teeth
 4. (dropped) inside the drawn eyes at R_EYE: same staircase problem
Designed features never change: drawn eyes (views/autocheck_protect.npy), glasses frames in their design boxes,
grandpa's buckle and buttons (views/reg_protect_final.npy, built by this script when missing).
usage: python regularize_job.py in.npz out.npz
"""
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
sys.path.insert(0, str(H))
import face_design as FD  # noqa: E402
from face_geo import WIN  # noqa: E402
from regularize_labels import regularize, smooth_mm  # noqa: E402

R_ALL, R_HAIR, R_FINE, R_TEETH, R_EYE = 0.45, 0.9, 0.3, 0.5, 0.25   # smooth_mm radii (mm, isotropic)
HAIR = {0: 4, 1: 4, 2: 1, 3: 1, 4: 1, 5: 1}

src, dst = sys.argv[1], sys.argv[2]
z = np.load(src)
V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
L = np.asarray(z["l"]).astype(np.int64)
par = np.asarray(z["parent"])
c = V[F].mean(1)
person = np.load(H / "person.npy").astype(int)[par]
eye = np.load(H / "views" / "autocheck_protect.npy")[par]
fr = np.zeros(len(F), bool)
for p, ((x0, x1, z0, z1), fc) in FD.GLASSES.items():
    fr |= (person == p) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1) & (L == fc)
gp = person == 0
prot = eye | fr | (gp & (L == 4) & (c[:, 2] < 72)) | (gp & (L == 1) & (c[:, 2] > 64) & (c[:, 2] < 99) & (c[:, 1] < 0))
print(f"protected: eyes {eye.sum():,}, frames {fr.sum():,}, total {prot.sum():,}")

C = {}
L1 = L      # the global R_ALL pass is NOT used: it staircased exact cuts; autocheck.py does the global cleanup
args = (H / "views" / "eye_args.txt").read_text().split()
eyewins = [tuple(map(float, args[i + 1:i + 5])) for i, a_ in enumerate(args) if a_ == "--win"]
brow = np.zeros(len(F), bool)          # brow bands above each drawn eye: the hair pass never touches them (protecting
for x0, x1, z0, z1 in eyewins:          # only the black brow faces let the skin around them flip to black: spiky brows)
    brow |= (c[:, 0] > x0 - 1.5) & (c[:, 0] < x1 + 1.5) & (c[:, 2] > z1 - 1.0) & (c[:, 2] < z1 + 5.0)
L2 = L1
for p, (x0, x1, z0, z1) in WIN.items():
    zone = (person == p) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
    hair = HAIR[p]
    pr = prot | (brow & (hair == 1))
    mz = zone & ~(brow & (hair == 1))
    L2 = smooth_mm(V, F, L2, R_HAIR, pr, may_change=mz, labels_only=[0, hair], voters=0.25, cache=C)
    L2 = smooth_mm(V, F, L2, R_FINE, pr, may_change=mz, labels_only=[0, hair], cache=C)
mouth = np.zeros(len(F), bool)
for p, (x0, x1, z0, z1) in FD.MOUTH.items():
    mouth |= (person == p) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
L3 = smooth_mm(V, F, L2, R_TEETH, prot, may_change=mouth, labels_only=[0, 2], cache=C)
# the drawn eyes stay exact (an R_EYE pass jagged the contour-split highlights)
out = {k: z[k] for k in z.files}
out["l"] = L3.astype(z["l"].dtype)
np.savez(dst, **out)
print(f"wrote {dst}: {int((L3 != L).sum()):,} faces changed")
