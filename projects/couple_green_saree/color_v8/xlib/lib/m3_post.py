"""m3 step 3 (e3d): harden the soft labels with a crease-attenuated Potts alpha-expansion (unary -log p).
usage: m3_post.py WHO P.npy [--inp npz] [--lam 1.0]"""
import sys, json, argparse, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
from crease_snap import alpha_expansion
ap = argparse.ArgumentParser(); ap.add_argument("who"); ap.add_argument("p"); ap.add_argument("--inp")
ap.add_argument("--lam", type=float, default=1.0); a = ap.parse_args()
t0 = time.time()
who = a.who
d = C.load(a.inp or C.X / f"base/{who}.npz")
z = np.load(C.X / f"m3_diffrender/{who}_in.npz")
P = np.load(a.p)
L = d["l"].astype(np.int64); edit = z["edit"]
fa, fb = z["fa"], z["fb"]
w = a.lam * z["elen"] / z["elen"].mean() * np.exp(-4 * z["crease"])
ar = z["area"]; arn = ar / ar.mean()
U = arn[:, None] * -np.log(np.clip(P, 1e-4, 1))
ids = np.flatnonzero(edit); idx = np.full(len(L), -1); idx[ids] = np.arange(len(ids))
Ue = U[ids].copy()
K = [0, 1, 2]
for x, y in ((fa, fb), (fb, fa)):
    m = edit[x] & ~edit[y]
    for j in K:
        np.add.at(Ue[:, j], idx[x[m]], w[m] * (L[y[m]] != j))
both = edit[fa] & edit[fb]
lab = alpha_expansion(Ue, idx[fa[both]], idx[fb[both]], w[both], np.clip(L[ids], 0, 2), iters=3, log=print)
L2 = L.copy(); L2[ids] = lab
d2 = dict(d); d2["l"] = L2.astype(np.uint8)
d2, npr = C.prune_islands(d2, labels=(0, 1, 2), max_mm2=0.5, keep=~edit)
ch = d2["l"] != L
info = dict(changed_mm2=round(float(C.face_areas(d["v"], d["f"])[ch].sum()), 3), pruned=npr,
            soft_argmax_changed=int((P.argmax(1)[edit] != np.clip(L[edit], 0, 2)).sum()), runtime_post_s=round(time.time() - t0, 1))
C.save(C.X / f"m3_diffrender/{who}.npz", d2)
json.dump(info, open(C.X / f"m3_diffrender/{who}.json", "w"), indent=1)
print(who, info)
