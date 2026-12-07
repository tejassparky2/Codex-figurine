"""Couple gown + sherwani: finished colours on the WHOLE model (copied from family_70th color/whole_model.py).
printable.npz + labels.npy -> mode filter (0.5 mm / 60 % / 3 passes, eye windows protected) -> Codex contour split
(--t-iter 10) -> Pixar eyes painted from views/eye_cls.npy by decal_refine (levels 2) -> whole/cs_e.npz (v, f, l, parent)
Labels: 0 skin 1 black 2 white 3 gold 4 purple.  person.npy: 0 bride, 1 groom.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
ROOT = H.parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from mode_filter import mode_filter  # noqa: E402

PY = sys.executable
CS = ROOT.parent / "Codex-figurine" / "wedding-u1-skill" / "coloring" / "contour_split.py"
out = H / "whole"; out.mkdir(exist_ok=True)
z = np.load(H / "printable.npz"); V, F = z["v"].astype(float), z["f"].astype(np.int64)
lab = np.load(H / sys.argv[1] if len(sys.argv) > 1 else H / "labels.npy").astype(int)
person = np.load(H / "person.npy").astype(int)
ALLOW = np.zeros((2, 5), bool)
ALLOW[0, [0, 1, 2, 3]] = True
ALLOW[1, [0, 1, 2, 3, 4]] = True
lab0 = lab.copy()
args = (H / "views" / "face_args.txt").read_text().split()
wins = [tuple(map(float, args[i + 1:i + 5])) for i, a in enumerate(args) if a == "--win"]
c = V[F].mean(1)
prot = np.zeros(len(F), bool)
for x0, x1, z0, z1 in wins:
    prot |= (c[:, 0] >= x0) & (c[:, 0] <= x1) & (c[:, 2] >= z0) & (c[:, 2] <= z1)
lab = mode_filter(V, F, lab, 0.5, 0.6, 3, prot, ()).astype(int)
bad = ~ALLOW[person, lab]
lab[bad] = lab0[bad]
print(f"mode filter: {(lab != lab0).sum()} faces changed, {bad.sum()} not-allowed votes undone")
lab = lab.astype(np.uint8)
np.savez(out / "m.npz", v=V, f=F.astype(np.int32), l=lab); np.save(out / "m_l.npy", lab)
subprocess.run([PY, str(CS), str(out / "m.npz"), str(out / "m_l.npy"), str(out / "cs.npz"), "--t-iter", "10"], check=True)
cz = dict(np.load(out / "cs.npz"))
pp_ = person[cz["parent"]]; ll = np.asarray(cz["l"]).astype(int)
bad = ~ALLOW[pp_, ll]
ll[bad] = lab[cz["parent"][bad]]; cz["l"] = ll.astype(np.uint8)
np.savez(out / "cs.npz", **cz)
print(f"contour split: {bad.sum()} faces reset to their own person's colours")
if "--body-only" in sys.argv[2:]:
    (out / "cs.npz").replace(out / "cs_e.npz")
    print("whole model (body only) done:", len(cz["f"]), "faces")
    raise SystemExit(0)
eargs = (H / "views" / "face_args.txt").read_text().split()
subprocess.run([PY, str(ROOT / "scripts" / "decal_refine.py"), str(out / "cs.npz"), str(H / "views" / "face_cls.npy"),
                str(H / "views" / "eye_ids_printable.npy"), str(out / "cs_e.npz"), *eargs, "--levels", "2"], check=True)
e = np.load(out / "cs_e.npz")
print("whole model done:", len(e["f"]), "faces")
