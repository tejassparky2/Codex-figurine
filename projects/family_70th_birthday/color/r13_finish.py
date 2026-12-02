"""Family 70th round 13: 3D speck merge on the regularised + targeted model (the image-space autocheck --fix did not
converge over six views, so fixes are made on the surface and autocheck only measures).
usage: python r13_finish.py in.npz out.npz"""
import sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
from regularize_labels import despeck  # noqa: E402
MIN_MM2 = 0.6
z = np.load(sys.argv[1])
V, F, L = np.asarray(z["v"], float), np.asarray(z["f"], np.int64), np.asarray(z["l"]).astype(np.int64)
prot = np.load(H / "views" / "reg_protect_final.npy")
out = despeck(V, F, L, MIN_MM2, prot)
# faces: the leak score counts islands under 1.5 mm2 in the face windows as leaks; merge those too (skin/hair/brow
# colours only, so designed small pieces elsewhere - earrings, buttons - are never touched)
sys.path.insert(0, str(H))
from face_geo import WIN  # noqa: E402
c = V[F].mean(1)
person = np.load(H / "person.npy").astype(int)[np.asarray(z["parent"])]
face = np.zeros(len(F), bool)
for p_, (x0, x1, z0, z1) in WIN.items():
    face |= (person == p_) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
out = despeck(V, F, out, 1.5, prot, may_change=face, labels_only=[0, 1, 4])
d = {k: z[k] for k in z.files}
d["l"] = out.astype(z["l"].dtype)
np.savez(sys.argv[2], **d)
print(f"wrote {sys.argv[2]}: {int((out != L).sum()):,} faces changed")
