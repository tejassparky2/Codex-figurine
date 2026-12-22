"""m8: incidence-gated projection of the art + crease-attenuated Potts graph cut (Gemini #3 / ChatGPT view weights).
per face: art votes from the front render (weight = visible, eroded 2 px at depth jumps x ramp(n.v)^2 (cos 0.25 -> 0.70)
x registration confidence); conf = mean weight of its pixels.  unary = conf * -log P_art + (1 - conf) * -log P_prior,
prior = the baseline label (0.8).  Faces with no reliable view keep the prior (UNKNOWN, never normalised noise).
pairwise = lam * edge_len / mean_len * exp(-4 crease), crease = valley strength / p90.  alpha-expansion over
skin/black/white; fixed = gold/green/red + glasses; the eye zone (2.4 mm round each iris) is kept OUT of the MRF.
usage: m8_gate.py WHO [--in base/WHO.npz] [--lam 1.5] [--out m8_gate/WHO.npz]"""
import sys, json, time, argparse
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

ap = argparse.ArgumentParser()
ap.add_argument("who"); ap.add_argument("--inp"); ap.add_argument("--lam", type=float, default=1.5)
ap.add_argument("--out"); ap.add_argument("--prior", type=float, default=0.8)
a = ap.parse_args()
who = a.who
t0 = time.time()
d = C.load(a.inp or C.X / f"base/{who}.npz")
V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
fx = C.fixed_mask(d, who)
ez = C.eye_zone(d, who, 2.4)
vt = C.face_votes(d, who)
P = vt["P"]; conf = np.clip(vt["conf"], 0, 1)
K = [C.SKIN, C.BLACK, C.WHITE]
eps = 0.02
Part = (P + eps) / (P.sum(1, keepdims=True) + 3 * eps)
prior = np.full((len(F), 3), (1 - a.prior) / 2)
for j, k in enumerate(K):
    prior[L == k, j] = a.prior
ar = C.face_areas(V, F); arn = ar / ar.mean()
U = arn[:, None] * (conf[:, None] * -np.log(Part) + (1 - conf[:, None]) * -np.log(prior))
edit = ~fx & ~ez & np.isin(L, K)
# pairwise
fa, fb, e = C.face_adj(F, len(V))
elen = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
valley, ridge, Hs = C.valley_strength(d)
vn = valley / max(np.percentile(valley[valley > 0], 90), 1e-6)
crease = np.clip((vn[e[:, 0]] + vn[e[:, 1]]) / 2, 0, 1)
w = a.lam * elen / elen.mean() * np.exp(-4 * crease)
# restrict the graph to edit faces; edges to non-edit faces -> unary
idx = np.full(len(F), -1); ids = np.flatnonzero(edit); idx[ids] = np.arange(len(ids))
Ue = U[ids].copy()
both = edit[fa] & edit[fb]
for x, y in ((fa, fb), (fb, fa)):
    m = edit[x] & ~edit[y]
    ly = L[y[m]]
    for j, k in enumerate(K):
        add = w[m] * (ly != k)
        np.add.at(Ue[:, j], idx[x[m]], add)
from crease_snap import alpha_expansion
init = np.searchsorted(np.array(K), np.clip(L[ids], 0, 2))
init = np.array([K.index(l) for l in L[ids]])
lab = alpha_expansion(Ue, idx[fa[both]], idx[fb[both]], w[both], init, iters=3, log=print)
L2 = L.copy(); L2[ids] = np.array(K)[lab]
d2 = dict(d); d2["l"] = L2.astype(np.uint8)
changed = L2 != L
info = dict(changed_faces=int(changed.sum()), changed_mm2=round(float(ar[changed].sum()), 3),
            to_black_mm2=round(float(ar[changed & (L2 == C.BLACK)].sum()), 3),
            to_skin_mm2=round(float(ar[changed & (L2 == C.SKIN)].sum()), 3),
            to_white_mm2=round(float(ar[changed & (L2 == C.WHITE)].sum()), 3),
            faces_with_evidence=int((conf > 0.05).sum()), unknown_faces=int((edit & (conf <= 0.05)).sum()),
            lam=a.lam, runtime_s=round(time.time() - t0, 1))
out = Path(a.out) if a.out else C.X / f"m8_gate/{who}.npz"
C.save(out, d2)
json.dump(info, open(out.with_suffix(".json"), "w"), indent=1)
print(who, info)
