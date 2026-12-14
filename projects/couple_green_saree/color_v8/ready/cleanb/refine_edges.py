"""Clean colour edges by cutting triangles along a smooth boundary (projects/maroon_refine.py, the proven contour split,
as an npz -> npz step).  Geometry unchanged: new vertices lie on the original edges, conforming, watertight.
Each label's share is averaged onto the vertices (area-weighted); a vertex takes the label with the largest share
(ITER light passes = topology), cut positions use a smoother field (T_ITER 1-ring passes) so boundaries follow smooth
curves; a triangle whose own label is none of its corners' labels (a sub-triangle dot) keeps its label in every piece.
Per-face arrays (cap, ...) are carried to the children.
usage: refine_edges.py in.npz out.npz [T_ITER=4] [ITER=0] [protect.json]
protect.json: [[x0,x1,z0,z1,ymax], ...]: children of faces whose centre is in a box keep the parent's label exactly
(designed eyes / bindi / nath stay as they were; the split geometry stays conforming)."""
import sys
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix, diags
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "scripts"))
import meshutil
src, dst = sys.argv[1], sys.argv[2]
T_ITER = int(sys.argv[3]) if len(sys.argv) > 3 else 4
ITER = int(sys.argv[4]) if len(sys.argv) > 4 else 0
PROT = __import__("json").load(open(sys.argv[5])) if len(sys.argv) > 5 else []
z = np.load(src)
v, f = z["v"].astype(float), z["f"].astype(np.int64)
lab = z["l"].astype(np.int64)
extra = {k: np.asarray(z[k]) for k in z.files if k not in ("v", "f", "l") and np.asarray(z[k]).shape[:1] == (len(f),)}
NP = int(lab.max()) + 1; nv, n = len(v), len(f); area = meshutil.face_areas(v, f)
ev = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
Av = csr_matrix((np.ones(2 * len(ev)), (np.r_[ev[:, 0], ev[:, 1]], np.r_[ev[:, 1], ev[:, 0]])), shape=(nv, nv))
Av.data[:] = 1.0; Av = Av + diags(np.ones(nv)); Av = diags(1.0 / np.asarray(Av.sum(1)).ravel()) @ Av
Fv = csr_matrix((np.repeat(area, 3), (f.ravel(), np.repeat(np.arange(n), 3))), shape=(nv, n))
Fv = diags(1.0 / np.maximum(np.asarray(Fv.sum(1)).ravel(), 1e-12)) @ Fv
X = np.zeros((nv, NP))
for k in range(NP):
    X[:, k] = Fv @ (lab == k).astype(float)
for _ in range(ITER):
    X = Av @ X
Lv = X.argmax(1); L3 = Lv[f]
for _ in range(T_ITER):
    X = Av @ X
same = (L3[:, 0] == L3[:, 1]) & (L3[:, 1] == L3[:, 2])
own = (L3 == lab[:, None]).any(1)
a_, b_ = np.minimum(ev[:, 0], ev[:, 1]), np.maximum(ev[:, 0], ev[:, 1])
diff = Lv[a_] != Lv[b_]
keys = np.unique(a_[diff] * nv + b_[diff]); ka, kb = keys // nv, keys % nv
la, lb = Lv[ka], Lv[kb]
pa = X[ka, la] - X[ka, lb]; pb = X[kb, la] - X[kb, lb]
t = np.clip(pa / np.maximum(pa - pb, 1e-12), 0.05, 0.95)
P = v[ka] * (1 - t)[:, None] + v[kb] * t[:, None]
eidx = nv + np.arange(len(keys))


def epoint(u, w):
    k = np.minimum(u, w) * nv + np.maximum(u, w)
    return eidx[np.searchsorted(keys, k)]


newv = [v, P]; nextv = nv + len(keys)
F_out = [f[same]]; L_out = [lab[same]]; PAR = [np.flatnonzero(same)]
idx2 = np.flatnonzero(~same)
f2 = f[idx2]; L2 = L3[idx2]
three = (L2[:, 0] != L2[:, 1]) & (L2[:, 1] != L2[:, 2]) & (L2[:, 0] != L2[:, 2])
t2 = np.flatnonzero(~three); ff = f2[t2]; ll = L2[t2]
odd = np.where(ll[:, 1] == ll[:, 2], 0, np.where(ll[:, 0] == ll[:, 2], 1, 2))
rot = np.stack([odd, (odd + 1) % 3, (odd + 2) % 3], 1)
p, q, r = [ff[np.arange(len(ff)), rot[:, i]] for i in range(3)]
lp = Lv[p]; lq = Lv[q]
epq = epoint(p, q); epr = epoint(p, r)
keep = own[idx2[t2]]; fl = lab[idx2[t2]]; par = idx2[t2]
F_out += [np.stack([p, epq, epr], 1), np.stack([epq, q, r], 1), np.stack([epq, r, epr], 1)]
L_out += [np.where(keep, lp, fl), np.where(keep, lq, fl), np.where(keep, lq, fl)]
PAR += [par, par, par]
t3 = np.flatnonzero(three)
if len(t3):
    ff = f2[t3]; p, q, r = ff[:, 0], ff[:, 1], ff[:, 2]
    m = nextv + np.arange(len(t3)); newv.append(v[ff].mean(1)); nextv += len(t3)
    epq, eqr, erp = epoint(p, q), epoint(q, r), epoint(r, p)
    keep = own[idx2[t3]]; fl = lab[idx2[t3]]; par = idx2[t3]
    for (c, e1, e2) in ((p, epq, erp), (q, eqr, epq), (r, erp, eqr)):
        lc = Lv[c]
        F_out += [np.stack([c, e1, m], 1), np.stack([c, m, e2], 1)]
        L_out += [np.where(keep, lc, fl), np.where(keep, lc, fl)]
        PAR += [par, par]
V = np.concatenate(newv); F = np.concatenate(F_out); L = np.concatenate(L_out); PARENT = np.concatenate(PAR)
if PROT:
    cf = v[f].mean(1); pm = np.zeros(n, bool)
    for b in PROT:
        pm |= (cf[:, 0] >= b[0]) & (cf[:, 0] <= b[1]) & (cf[:, 2] >= b[2]) & (cf[:, 2] <= b[3]) & (cf[:, 1] <= b[4])
    keepm = pm[PARENT]; L[keepm] = lab[PARENT[keepm]]
    print("protected parents", int(pm.sum()), "children kept", int(keepm.sum()))
rep = meshutil.topology_report(V, F)
print("refined: %d -> %d faces (%d split edges, %d three-colour triangles), T_ITER %d ITER %d"
      % (n, len(F), len(keys), len(t3), T_ITER, ITER))
print(rep)
a0 = area.sum(); a1 = meshutil.face_areas(V, F).sum(); print("surface area %.3f -> %.3f mm2" % (a0, a1))
out = {"v": V.astype(z["v"].dtype), "f": F.astype(z["f"].dtype), "l": L.astype(z["l"].dtype), "parent": PARENT}
for k, a in extra.items():
    out[k] = a[PARENT]
np.savez(dst, **out)
print("wrote", dst, {k: int(np.asarray(out[k]).sum()) for k in extra if out[k].dtype == bool})
