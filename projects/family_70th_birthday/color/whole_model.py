"""Family 70th: finished colours on the WHOLE model, for the customer review renders (docs/COLOUR_CHAIN.md tail).
printable.npz + labels.npy -> mode filter (eye windows protected) -> contour split -> Pixar eyes (eyes_pixar.py maps,
decal_refine levels 3) -> whole/cs_e.npz (v, f, l, parent).  The print parts reuse the same eye maps.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix

H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from mode_filter import mode_filter  # noqa: E402

PY = sys.executable
CS = ROOT.parent / "Codex-figurine" / "wedding-u1-skill" / "coloring" / "contour_split.py"
out = H / "whole"; out.mkdir(exist_ok=True)
z = np.load(H / "printable.npz"); V, F = z["v"].astype(float), z["f"].astype(np.int64)
lab = np.load(H / "labels_final.npy").astype(int)          # cleanup -> crease_snap -> finalize_labels
person = np.load(H / "person.npy").astype(int)
OWN = {0: [0, 1, 2, 3, 4], 1: [0, 1, 2, 4, 6, 7], 2: [0, 1, 2, 8], 3: [0, 1, 2, 5, 9], 4: [0, 1, 2, 5, 6], 5: [0, 1, 2, 3, 8]}
ALLOW = np.zeros((6, 10), bool)
for p_, cs_ in OWN.items():
    ALLOW[p_, cs_] = True
lab0 = lab.copy()
args = (H / "views" / "eye_args.txt").read_text().split()
wins = [tuple(map(float, args[i + 1:i + 5])) for i, a in enumerate(args) if a == "--win"]
c = V[F].mean(1)
prot = np.zeros(len(F), bool)
for x0, x1, z0, z1 in wins:
    prot |= (c[:, 0] >= x0) & (c[:, 0] <= x1) & (c[:, 2] >= z0) & (c[:, 2] <= z1)
prot |= np.load(H / "views" / "clean_protect.npy")     # brows, glasses, buttons as well
lab = mode_filter(V, F, lab, 0.5, 0.6, 3, prot, ()).astype(int)
bad = ~ALLOW[person, lab]                         # the filter votes across contacts: keep each person's colours
lab[bad] = lab0[bad]; lab = lab.astype(np.uint8)
print(f"mode filter: {bad.sum()} cross-person votes undone")
# the 2-D face design voted onto the base triangles (majority of each face's pixels), so contour split draws smooth
# hairlines and face borders without refining whole heads (repo rule: keep decal windows tight)
Dm = np.load(H / "views" / "face_cls.npy"); Jm = np.load(H / "views" / "face_ids.npy")
okp = (Jm >= 0) & (Dm >= 0)
fid, cl = Jm[okp].astype(np.int64), Dm[okp].astype(np.int64)
votes = coo_matrix((np.ones(len(fid)), (fid, cl)), shape=(len(F), 10)).toarray()
tot = votes.sum(1); best = votes.argmax(1)
take = (tot >= 3) & (votes.max(1) >= 0.5 * tot) & ALLOW[person, best]
lab = lab.astype(int); lab[take] = best[take]; lab = lab.astype(np.uint8)
print(f"face design voted onto {take.sum()} base faces")
np.savez(out / "m.npz", v=V, f=F.astype(np.int32), l=lab); np.save(out / "m_l.npy", lab)
print("mode filter done", flush=True)
subprocess.run([PY, str(CS), str(out / "m.npz"), str(out / "m_l.npy"), str(out / "cs.npz"), "--t-iter", "10"], check=True)
cz = dict(np.load(out / "cs.npz"))
pp_ = person[cz["parent"]]; ll = np.asarray(cz["l"]).astype(int)
bad = ~ALLOW[pp_, ll]                                # contour split corners take a neighbour's colour at contacts
ll[bad] = lab[cz["parent"][bad]]; cz["l"] = ll.astype(np.uint8)
np.savez(out / "cs.npz", **cz)
print(f"contour split: {bad.sum()} cross-person faces reset to their own colour")
# every face drawn from its 2-D design (face_design.py: smooth hair/skin, specs, brows, teeth, Pixar eyes)
fargs = (H / "views" / "feature_args.txt").read_text().split()
subprocess.run([PY, str(ROOT / "scripts" / "decal_refine.py"), str(out / "cs.npz"), str(H / "views" / "face_cls.npy"),
                str(H / "views" / "face_ids.npy"), str(out / "cs_e.npz"), *fargs, "--levels", "2"], check=True)
e = np.load(out / "cs_e.npz")
np.save(out / "cs_e_l.npy", np.asarray(e["l"]).astype(np.int64))
print("whole model done:", len(e["f"]), "faces")
