"""Split the fused couple into him (0) and her (1) along where they touch, so every limb stays with its owner.
Graph cut (PyMaxflow, 2 labels).  Hard anchors: his white kurta (big white components; her only white is tiny eye
whites), her red blouse/border, each person's legs below 60 mm on their own side, each head (black hair cluster).
Edges are cheap along concave creases (a hand resting on a shoulder, arm against the side) and expensive on smooth
convex skin, so the cut runs along the contact, not through a wrist.  Islands rejoin the person around them.
usage: segment_r1.py rough.npz out_dir picks.json   (color_r1: + his RIGHT hand anchored to him, RULES 5.14)
out: person.npy (int8 per face), seg_people.png (grey him, red her), seg_contacts.png (close-ups)"""
import sys
from pathlib import Path
sys.path.insert(0, "scripts")
import numpy as np, maxflow
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import meshops, glb_check as g

z = np.load(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
V = z["v"].astype(float); F = z["f"].astype(np.int64); lab = z["l"].astype(int)
WHITE, GREEN, GOLD, RED, SKIN, BLACK = range(6)
c = V[F].mean(1); x, y, zz = c.T
nrm, area = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V))
L = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
W = 3.0 * L * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 18.0) ** 2))

def comps(mask):
    s = mask[fa] & mask[fb]
    n, cp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(len(F), len(F))), directed=False)
    return cp, np.bincount(cp, area, n)

# legs: the floor footprint splits cleanly
low = zz < 60
h, e = np.histogram(x[low], 120, weights=area[low]); mid = (e[:-1] + e[1:]) / 2
inner = (mid > np.percentile(x, 25)) & (mid < np.percentile(x, 75))
x0 = float(mid[inner][np.argmin(h[inner])])
# heads: black hair high up, two clusters in x
hair = (lab == BLACK) & (zz > 140)
xa, xb = np.percentile(x[hair], 10), np.percentile(x[hair], 90)
for _ in range(10):
    k = np.abs(x[hair] - xa) > np.abs(x[hair] - xb)
    xa, xb = x[hair][~k].mean(), x[hair][k].mean()
him_head = hair & (np.abs(x - xa) < np.abs(x - xb))
her_head = hair & ~him_head
hz, sz_ = zz[him_head].max(), zz[her_head].max()
print(f"x0 {x0:.1f}; hair clusters x {xa:.1f} (top {hz:.1f}) / {xb:.1f} (top {sz_:.1f})")
cp, ca = comps(lab == WHITE)
big_white = (lab == WHITE) & (ca[cp] > 20.0)
cp, ca = comps(lab == RED)
big_red = (lab == RED) & (ca[cp] > 5.0)
# his LEFT arm hangs behind, between them (art: it goes round her; Tripo gave its sleeve her red texture and made
# the hand on her far shoulder with no arm).  Sections at z 110-150 (seg_m1/sections.png): a closed loop at
# x -8..12, y > 13.  It is his; the armless hand on her shoulder stays hers.
back_arm = (y > 18) & (x > -5) & (x < 9) & (zz > 115) & (zz < 148)   # core only; the cut finds the crease
A0 = big_white | (low & (x < x0 - 3)) | him_head | back_arm
A1 = (big_red & ~back_arm) | (low & (x > x0 + 3)) | her_head
# color_r1 (BRIEF, RULES 5.14): his RIGHT hand on her near upper arm goes to HIM, so the joint is the palm/finger
# contact on her sleeve/arm (hidden under his hand), not a ring at his gold cuff on the front.  Points picked on the
# grey sculpt (work/pick_hand.py, hand_picks.png): dorsum, knuckles, finger tops -> him; her arm away from it -> her.
import json
from scipy.spatial import cKDTree
pk = json.load(open(sys.argv[3]))
tr = cKDTree(c)
for who, arr in (("him", None), ("her", None)):
    idx = sorted({i for q in pk[who] for i in tr.query_ball_point(q, 0.7)})
    m = np.zeros(len(F), bool); m[idx] = True
    print(f"pick anchors {who}: {len(pk[who])} points, {m.sum()} faces, {area[m].sum():.1f} mm2")
    if who == "him":
        A0 |= m; A1 &= ~m
    else:
        A1 |= m; A0 &= ~m
both = A0 & A1
print(f"anchor clash faces: {both.sum()} ({area[both].sum():.1f} mm2) -> left free")
A0 &= ~both; A1 &= ~both
BIG = 1e4
gr = maxflow.Graph[float](len(F), len(fa)); gr.add_nodes(len(F))
gr.add_edges(fa, fb, W, W)
# source side = him; cost of NOT being him on A0 faces is BIG; a weak x prior elsewhere breaks ties
prior = 0.02 * area * np.clip((x - x0) / 15.0, -1, 1)
src = np.where(A0, BIG, np.maximum(-prior, 0)); snk = np.where(A1, BIG, np.maximum(prior, 0))
gr.add_grid_tedges(np.arange(len(F)), src, snk); flow = gr.maxflow()
person = gr.get_grid_segments(np.arange(len(F))).astype(np.int8)    # True = sink side = her
for _ in range(3):
    same = person[fa] == person[fb]
    n, cp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))), directed=False)
    ca = np.bincount(cp, area, n)
    main = np.zeros(n, bool)
    for p in (0, 1):
        cs = np.unique(cp[person == p]); main[cs[np.argmax(ca[cs])]] = True
    isl = ~main[cp]
    if not isl.any():
        break
    print(f"islands flipped: {len(np.unique(cp[isl]))} patches, {area[isl].sum():.1f} mm2")
    person = np.where(isl, 1 - person, person).astype(np.int8)
np.save(out / "person.npy", person)
seam = person[fa] != person[fb]
print(f"cut cost {flow:.1f}; seam length {L[seam].sum():.1f} mm")
N = ["white", "green", "gold", "red", "skin", "black"]
for p, nm in ((0, "him"), (1, "her")):
    s = person == p; a = np.bincount(lab[s], area[s], 6)
    print(f"{nm}: {area[s].sum():.0f} mm2, x {x[s].min():.1f}..{x[s].max():.1f}, z top {zz[s].max():.1f}; "
          + " ".join(f"{N[j]} {a[j]:.0f}" for j in range(6)))
PAL = np.array([[150, 150, 150], [210, 60, 60]], float)
Cv = np.zeros((len(V), 3))
for k in range(3):
    Cv[F[:, k]] = PAL[person]
Cv[np.unique(F[np.r_[fa[seam], fb[seam]]].ravel())] = [20, 20, 220]
ims = g.render(V, F, Cv, [0, 90, 180, 270], size=900)
g.strip(ims, ["front: grey him, red her, blue seam", "right", "back", "left"], out / "seg_people.png")
