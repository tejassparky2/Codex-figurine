"""Split the fused couple bust into groom (0) and bride (1) along where they touch (owner OK 2026-12-15: "Split it").
Same method as couple_green_saree/tools/segment_couple.py (graph cut, PyMaxflow): edges are cheap along concave
creases and across clothing-owner colour changes (brown | purple/orange/gold), expensive on smooth convex surfaces,
so the cut runs along the contact (her palm on his chest, his arm round her back), not through a wrist.
Hard anchors: his jacket (big brown components), his hair (black, x < -6, z > 100); her saree/blouse/gold/bindi (big
components), her hair (black, x > 14, z > 70).  Islands rejoin the person around them.
usage: s1_person.py IN.npz OUT_DIR   -> person.npy (int8 per face), seg_people.png"""
import sys
from pathlib import Path
sys.path.insert(0, "scripts")
import numpy as np, maxflow
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import meshops, glb_check as g
z = np.load(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
V = z["v"].astype(float); F = z["f"].astype(np.int64); lab = z["l"].astype(int)
SKIN, BLACK, WHITE, BROWN, PURPLE, ORANGE, GOLD, RED = range(8)
c = V[F].mean(1); x, y, zz = c.T
nrm, area = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V))
L = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
W = 3.0 * L * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 18.0) ** 2))
HIS = np.isin(lab, [BROWN]); HERS = np.isin(lab, [PURPLE, ORANGE, GOLD, RED])
owner_change = (HIS[fa] & HERS[fb]) | (HERS[fa] & HIS[fb])
# owner-colour cheap edges DROPPED (r2): brown paint leaked onto her blouse back and pulled the cut onto it
def comps(mask):
    s = mask[fa] & mask[fb]
    n, cp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(len(F), len(F))), directed=False)
    return cp, np.bincount(cp, area, n)
cp, ca = comps(HIS); big_his = HIS & (ca[cp] > 150.0) & (x < 0)   # his jacket core only: the brown leak on her back (x > 8) must stay free
cp, ca = comps(HERS); big_hers = HERS & (ca[cp] > 30.0)
him_head = (lab == BLACK) & (x < -6) & (zz > 100)
her_head = (lab == BLACK) & (x > 14) & (zz > 70)
A0 = big_his | him_head; A1 = big_hers | her_head
both = A0 & A1; A0 &= ~both; A1 &= ~both
print(f"anchors him {area[A0].sum():.0f} mm2, her {area[A1].sum():.0f} mm2, clash {area[both].sum():.1f}", flush=True)
BIG = 1e4
gr = maxflow.Graph[float](len(F), len(fa)); gr.add_nodes(len(F)); gr.add_edges(fa, fb, W, W)
prior = 0.02 * area * np.clip((x - 2.0) / 15.0, -1, 1)
src = np.where(A0, BIG, np.maximum(-prior, 0)); snk = np.where(A1, BIG, np.maximum(prior, 0))
gr.add_grid_tedges(np.arange(len(F)), src, snk); flow = gr.maxflow()
person = gr.get_grid_segments(np.arange(len(F))).astype(np.int8)
for _ in range(3):
    same = person[fa] == person[fb]
    n, cp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))), directed=False)
    ca = np.bincount(cp, area, n); main = np.zeros(n, bool)
    for p in (0, 1):
        cs = np.unique(cp[person == p]); main[cs[np.argmax(ca[cs])]] = True
    isl = ~main[cp]
    if not isl.any(): break
    print(f"islands flipped: {len(np.unique(cp[isl]))} patches, {area[isl].sum():.1f} mm2")
    person = np.where(isl, 1 - person, person).astype(np.int8)
np.save(out / "person.npy", person)
seam = person[fa] != person[fb]
print(f"cut cost {flow:.1f}; seam length {L[seam].sum():.1f} mm")
N = ["skin", "black", "white", "brown", "purple", "orange", "gold", "red"]
for p, nm in ((0, "groom"), (1, "bride")):
    s = person == p; a = np.bincount(lab[s], area[s], 8)
    print(f"{nm}: {area[s].sum():.0f} mm2, x {x[s].min():.1f}..{x[s].max():.1f}; " + " ".join(f"{N[j]} {a[j]:.0f}" for j in range(8)))
PAL = np.array([[150, 150, 150], [210, 60, 60]], float); Cv = np.zeros((len(V), 3))
for k in range(3): Cv[F[:, k]] = PAL[person]
Cv[np.unique(F[np.r_[fa[seam], fb[seam]]].ravel())] = [20, 20, 220]
ims = g.render(V, F, Cv, [0, 90, 180, 270], size=900)
g.strip(ims, ["front: grey groom, red bride, blue seam", "right", "back", "left"], out / "seg_people.png")
