"""Couple gown + sherwani: last fixes on whole/cs_e.npz, by connected colour patches (same label, shared edges).
  1. groom: skin patches < SKIN_MIN mm2 (Tripo's back buttons, a cuff button, specks in the beard) take the label they
     share the longest border with (purple on the coat, black in the beard);
  2. bride: skin on the back of her bodice under the hair (y > 3, z < 90, x -17..0) -> gold;
  3. eye windows: white patches < WHITE_MIN mm2 (eyeball slivers outside the drawn almond) -> skin;
  4. any patch < 0.3 mm2 -> longest-border neighbour (speck rule, print_gate limit).
out: whole/final.npz (v, f, l, parent), whole/person_final.npy
"""
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[3] / "scripts"))
import meshops  # noqa: E402

SKIN, BLACK, WHITE, GOLD, PURPLE = range(5)
SKIN_MIN, WHITE_MIN = 25.0, 1.0
z = dict(np.load(H / "whole" / "cs_e.npz"))
V, F, lab = z["v"].astype(float), z["f"].astype(np.int64), np.asarray(z["l"]).astype(int)
par = np.asarray(z["parent"]).astype(np.int64)
P = np.load(H / "person.npy").astype(int)[par]
n = len(F)
_, area = meshops.face_normals_areas(V, F)
c = V[F].mean(1)
x, y, zz = c.T
fa, fb, ev = meshops.face_adjacency(F, len(V))
L = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
args = (H / "views" / "face_args.txt").read_text().split()
wins = [tuple(map(float, args[i + 1:i + 5])) for i, a in enumerate(args) if a == "--win"][:4]
eyewin = np.zeros(n, bool)
for x0, x1, z0, z1 in wins:
    eyewin |= (x >= x0) & (x <= x1) & (zz >= z0) & (zz <= z1)


def patches(lb):
    same = (lb[fa] == lb[fb]) & (P[fa] == P[fb])
    nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
    return nc, comp, np.bincount(comp, weights=area, minlength=nc)


def to_neighbour(lb, sel_comp, comp, nc):
    d = (lb[fa] != lb[fb]) & (P[fa] == P[fb])
    a_, b_ = fa[d], fb[d]
    rows = np.r_[comp[a_], comp[b_]]; nb = np.r_[lb[b_], lb[a_]]; ln = np.r_[L[d], L[d]]
    k = sel_comp[rows]
    M = coo_matrix((ln[k], (rows[k], nb[k])), shape=(nc, 5)).toarray()
    take = sel_comp[comp] & (M[comp].sum(1) > 0)
    out = lb.copy(); out[take] = M.argmax(1)[comp][take]
    return out, area[take].sum()


lab0 = lab.copy()
back = (P == 0) & (lab == SKIN) & (y > 3) & (zz < 90) & (x > -17) & (x < 0)
lab[back] = GOLD
print(f"bride bodice back skin -> gold: {area[back].sum():.1f} mm2")
nc, comp, ca = patches(lab)
first = np.zeros(n, bool); first[np.unique(comp, return_index=True)[1]] = True
cl = np.zeros(nc, int); cl[comp] = lab; cp = np.zeros(nc, int); cp[comp] = P
in_eye = np.zeros(nc, bool); np.logical_or.at(in_eye, comp, eyewin)
sel = ((cl == SKIN) & (cp == 1) & (ca < SKIN_MIN)) | ((cl == WHITE) & in_eye & (ca < WHITE_MIN))
w_sel = (cl == WHITE) & in_eye & (ca < WHITE_MIN)
lab_w = lab.copy(); lab_w[w_sel[comp]] = SKIN                     # eyeball slivers: skin, not a neighbour vote
print(f"eye slivers -> skin: {int(w_sel.sum())} patches, {area[w_sel[comp]].sum():.2f} mm2")
s_sel = (cl == SKIN) & (cp == 1) & (ca < SKIN_MIN)
lab, moved = to_neighbour(lab_w, s_sel, comp, nc)
print(f"groom small skin patches -> neighbour: {int(s_sel.sum())} patches, {moved:.1f} mm2: "
      f"{sorted(np.round(ca[s_sel], 1).tolist())[-8:]}")
for it in range(4):
    nc, comp, ca = patches(lab)
    sp = ca < 0.3
    lab, moved = to_neighbour(lab, sp, comp, nc)
    print(f"specks pass {it + 1}: {int(sp.sum())} patches, {moved:.2f} mm2")
    if moved == 0:
        break
z["l"] = lab.astype(np.uint8)
np.savez(H / "whole" / "final.npz", **z)
np.save(H / "whole" / "person_final.npy", P.astype(np.int8))
print(f"changed {area[lab != lab0].sum():.1f} mm2; per colour:",
      {k: round(float(area[lab == i].sum())) for i, k in enumerate(["skin", "black", "white", "gold", "purple"])})
