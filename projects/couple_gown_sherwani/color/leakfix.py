"""Couple gown + sherwani, round 2 (owner circles 2026-12-03): the family-70th cleanup chain on whole/final.npz.
  A. bride arm | gown: crease-aware graph cut on skin/gold (skin and gown share one texture tone, so the boundary is put
     on the sculpted crease: cutting along a concave crease is cheap, along a smooth surface dear).  Skin wedges on the
     bodice sides, the dupatta lining and under her hand flip to gold.  Bangles and necklace stay (protected boxes).
  B. heads: smooth_mm skin/black 0.9 + 0.3 mm (hairlines, ear strands, cheek specks), the drawn eyes protected
  C. groom beard window: smooth_mm skin/black 0.5 + 0.3 mm (ragged beard edge), eyes and lips protected
  D. bride mouth: smooth_mm skin/white 0.5 mm (teeth edge)
  E. groom gold below the lowest button (z < 58: the patch by his right hand) -> purple
  F. the shoe toe under her hem (bride faces, dark texture, x 18..28, z < 7) -> groom person, black
  G. specks < 0.6 mm2 (face windows < 1.5 mm2) -> longest-border neighbour
in: whole/final.npz, person.npy, printable.npz -> out: whole/final_r2.npz, person_r2.npy (printable space)
"""
import sys
from pathlib import Path

import maxflow
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops  # noqa: E402
from regularize_labels import smooth_mm  # noqa: E402

SKIN, BLACK, WHITE, GOLD, PURPLE = range(5)
LAM = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
z = dict(np.load(H / "whole" / "final.npz"))
V, F = z["v"].astype(float), z["f"].astype(np.int64)
L = np.asarray(z["l"]).astype(np.int64)
par = np.asarray(z["parent"]).astype(np.int64)
person0 = np.load(H / "person.npy").astype(int)
P = person0[par]
pr = np.load(H / "printable.npz")
tex = pr["rgb"].astype(float).mean(1)[par]
n = len(F)
nrm, area = meshops.face_normals_areas(V, F)
c = V[F].mean(1)
x, y, zz = c.T
box = lambda x0, x1, z0, z1: (x > x0) & (x < x1) & (zz > z0) & (zz < z1)
fa, fb, ev = meshops.face_adjacency(F, len(V))
EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
args = (H / "views" / "face_args.txt").read_text().split()
wins = [tuple(map(float, args[i + 1:i + 5])) for i, a in enumerate(args) if a == "--win"]
eyewin = np.zeros(n, bool)
for x0, x1, z0, z1 in wins[:4]:
    eyewin |= box(x0, x1, z0, z1)
L0 = L.copy()

# ---- A. bride arm | gown crease cut
ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
w = LAM * EL * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 25.0) ** 2))
bangle = box(-19, -10, 56, 62.5) | box(3, 13, 72.5, 79.5)
reg = (P == 0) & np.isin(L, [SKIN, GOLD]) & box(-40, 20, 35, 86.5) & ~(bangle & (L == GOLD))
idx = np.flatnonzero(reg); m = np.full(n, -1); m[idx] = np.arange(len(idx))
g = maxflow.Graph[float](len(idx), 4 * len(idx)); g.add_nodes(len(idx))
src_cap = np.where(L[idx] == GOLD, area[idx], 0.0)      # cost of ending SKIN (sink side) when it is gold now
snk_cap = np.where(L[idx] == SKIN, area[idx], 0.0)      # cost of ending GOLD (source side) when it is skin now
both = (m[fa] >= 0) & (m[fb] >= 0)
g.add_edges(m[fa[both]], m[fb[both]], w[both], w[both])
for a_, b_ in ((fa, fb), (fb, fa)):                     # fixed neighbours: pay w when the free face differs
    k = (m[a_] >= 0) & (m[b_] < 0) & (P[a_] == P[b_])
    nb = L[b_[k]]
    np.add.at(snk_cap, m[a_[k]], np.where(nb == SKIN, w[k], 0.0))   # free face GOLD next to a fixed skin face
    np.add.at(src_cap, m[a_[k]], np.where(nb == GOLD, w[k], 0.0))   # free face SKIN next to a fixed gold face
g.add_grid_tedges(np.arange(len(idx)), src_cap, snk_cap); g.maxflow()
seg = g.get_grid_segments(np.arange(len(idx)))          # True = sink side = SKIN
L[idx] = np.where(seg, SKIN, GOLD)
print(f"A arm|gown cut (lam {LAM}): skin->gold {area[(L0 == SKIN) & (L == GOLD)].sum():.1f} mm2, "
      f"gold->skin {area[(L0 == GOLD) & (L == SKIN)].sum():.1f} mm2")

# ---- E. groom gold below the buttons
lo = (P == 1) & (L == GOLD) & (zz < 58)
L[lo] = PURPLE
print(f"E groom gold below z 58 -> purple: {area[lo].sum():.1f} mm2")
# ---- F. shoe toe under her hem
toe = (P == 0) & box(18, 28, -1, 7) & (tex < 70)
P = P.copy(); P[toe] = 1; L[toe] = BLACK
person = person0.copy(); person[par[toe]] = 1
print(f"F shoe toe -> groom, black: {area[toe].sum():.1f} mm2 ({int(toe.sum())} faces)")

C = {}
# ---- B. heads (skin/black), eyes protected
heads = ((P == 0) & box(-40, 12, 88, 140)) | ((P == 1) & box(12, 62, 97, 140))
beardwin = (P == 1) & box(*wins[4]) if len(wins) > 4 else np.zeros(n, bool)
prot = eyewin
L = smooth_mm(V, F, L, 0.9, prot, may_change=heads & ~beardwin, labels_only=[SKIN, BLACK], voters=0.25, cache=C)
L = smooth_mm(V, F, L, 0.3, prot, may_change=heads & ~beardwin, labels_only=[SKIN, BLACK], cache=C)
# ---- C. beard edge
L = smooth_mm(V, F, L, 0.5, prot, may_change=beardwin, labels_only=[SKIN, BLACK], cache=C)
L = smooth_mm(V, F, L, 0.3, prot, may_change=beardwin, labels_only=[SKIN, BLACK], cache=C)
# ---- D. teeth
mouth = (P == 0) & box(-16, -2, 96, 101.5)
L = smooth_mm(V, F, L, 0.5, prot, may_change=mouth, labels_only=[SKIN, WHITE], cache=C)
print(f"B-D smoothing: {area[(L != L0) & heads].sum():.1f} mm2 changed in the heads")


# ---- G. specks
def patches(lb):
    same = (lb[fa] == lb[fb]) & (P[fa] == P[fb])
    nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
    return nc, comp, np.bincount(comp, weights=area, minlength=nc)


face = heads | eyewin
for it in range(4):
    nc, comp, ca = patches(L)
    inface = np.zeros(nc, bool); np.logical_or.at(inface, comp, face & ~eyewin)
    ineye = np.zeros(nc, bool); np.logical_or.at(ineye, comp, eyewin)
    sel = ((ca < 0.6) | (inface & (ca < 1.5))) & ~ineye
    d = (L[fa] != L[fb]) & (P[fa] == P[fb]); a_, b_ = fa[d], fb[d]
    rows = np.r_[comp[a_], comp[b_]]; nb = np.r_[L[b_], L[a_]]; ln = np.r_[EL[d], EL[d]]; k = sel[rows]
    M = coo_matrix((ln[k], (rows[k], nb[k])), shape=(nc, 5)).toarray()
    take = sel[comp] & (M[comp].sum(1) > 0)
    L[take] = M.argmax(1)[comp][take]
    print(f"G specks pass {it + 1}: {int(sel.sum())} patches, {area[take].sum():.2f} mm2")
    if not take.any():
        break
z["l"] = L.astype(np.uint8)
np.savez(H / "whole" / "final_r2.npz", **z)
np.save(H / "person_r2.npy", person.astype(np.int8))
print(f"changed {area[L != L0].sum():.1f} mm2; per colour:",
      {k: round(float(area[L == i].sum())) for i, k in enumerate(["skin", "black", "white", "gold", "purple"])})
