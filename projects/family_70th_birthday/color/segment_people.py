"""Family 70th: split the fused bodies into one piece per person (owner rule: zero hand-painting ->
split first). Body 1 -> grandma | dad | girl, body 2 -> mom | boy; body 0 is grandpa already.

Graph cut (alpha expansion) per body: confident faces are anchored by colour + position (grandma owns
red/gold/silver and her own core; dad owns tan, his black hair and the white sleeve over grandma's shoulder;
the girl owns pink and brown; mom owns brown hair and red; the boy owns tan, light blue and his black hair).
Contact zones are left free, and the cut is cheap along concave creases (where a hand meets a shoulder),
expensive on smooth skin.
out: person.npy (per face: 0 grandpa 1 grandma 2 dad 3 girl 4 mom 5 boy), seg_*.png
"""
import sys
from pathlib import Path

import numpy as np
import maxflow

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import meshops  # noqa: E402
import people  # noqa: E402

H = Path(__file__).resolve().parent
V, F, B, lab, c, P = people.load()
x, y, zz = c.T
nrm, area = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V))
L = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
W_EDGE = 3.0 * L * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 18.0) ** 2))
SKIN, BLACK, WHITE, LBLUE, SILVER, BROWN, RED, GOLD, TAN, PINK = range(10)
from colorspace import srgb_to_lab  # noqa: E402
_t = np.asarray(srgb_to_lab(np.load(H / "printable.npz")["rgb"] / 255.0))
HAIR_TEX = (_t[:, 0] < 22) & (np.hypot(_t[:, 1], _t[:, 2]) < 22)     # dark, low-chroma texture = hair
BIG = 50.0


def solve(mask, persons, anchors):
    """alpha-expansion over `persons` on the faces in `mask`. anchors[p] = bool mask of confident faces."""
    idx = np.flatnonzero(mask)
    loc = np.full(len(F), -1); loc[idx] = np.arange(len(idx))
    e_ok = mask[fa] & mask[fb]
    ea, eb, w = loc[fa[e_ok]], loc[fb[e_ok]], W_EDGE[e_ok]
    n, K = len(idx), len(persons)
    U = np.zeros((n, K))
    for j, p in enumerate(persons):
        others = np.zeros(n, bool)
        for q in persons:
            if q != p:
                others |= anchors[q][idx]
        U[others, j] = BIG * area[idx][others]
    lb = np.argmin(U, 1)
    for it in range(4):
        changed = 0
        for a in range(K):
            li, lj = lb[ea], lb[eb]
            A = w * (li != lj); Bc = w * (li != a); Cc = w * (lj != a)
            lin = U[:, a] - U[np.arange(n), lb]
            np.add.at(lin, ea, Cc - A); np.add.at(lin, eb, -Cc)
            g = maxflow.Graph[float](n, len(ea)); g.add_nodes(n)
            g.add_edges(ea, eb, Bc + Cc - A, np.zeros(len(ea)))
            g.add_grid_tedges(np.arange(n), np.maximum(lin, 0), np.maximum(-lin, 0)); g.maxflow()
            new = np.where(g.get_grid_segments(np.arange(n)), a, lb)
            changed += int((new != lb).sum()); lb = new
        if not changed:
            break
    out = np.full(len(F), -1); out[idx] = np.array(persons)[lb]
    return out


person = np.full(len(F), -1)
person[B == 0] = 0

# ---- body 1: grandma (1) | dad (2) | girl (3): colour anchors + small sure cores, the rest is free
mid = B == 1
box = lambda x0, x1, y0, y1, z0, z1: (x > x0) & (x < x1) & (y > y0) & (y < y1) & (zz > z0) & (zz < z1)
anch = {
    1: mid & ((np.isin(lab, [RED, GOLD, SILVER]) & (x < -4)) | box(-40, -12, -30, 0, 98, 122)
              | box(-45, -12, -30, 30, 0, 20)),
    2: mid & ((lab == TAN) | ((lab == BLACK) & (zz > 112) & (x > -9)) | box(-2, 30, -30, -8, 110, 140)
              | ((lab == WHITE) & (x > -4) & (zz > 55) & (zz < 110) & (y > -4))
              | ((lab == WHITE) & (x < -4) & (zz > 84) & (zz < 98))
              | box(14, 36, 8, 30, 0, 25)),
    3: mid & (np.isin(lab, [PINK, BROWN]) | box(-5, 20, -30, -12, 55, 75) | box(-10, 18, -30, 3, 0, 35)
              | ((x > -12) & (zz > 25) & (zz < 85) & HAIR_TEX)),      # her long dark hair along grandma's side
}
anch[2] &= ~anch[3]
anch[1] &= ~anch[2] & ~anch[3]
person[mid] = solve(mid, [1, 2, 3], anch)[mid]

# ---- body 2: mom (4) | boy (5)
mb = B == 2
# geometric anchors (sections sec_mb_*.png): the boy stands front-left (x < 54, y < 2, head z 66-98);
# mom's hair falls behind his head (y > 6) and her left arm hangs behind (y 8-17); they hold hands at
# x 55-62, y -17..-10, z 48-62 and his head leans on her hair at x 50-58, y 0-6 -> those zones stay free.
# Labels are NOT used here: label.py's box masks put a false black/brown edge at x = 58.
# the boy's head is a sphere (fit: centre 43.8,-9.3,83.6, R 12.9); mom's neck and hair start just above it
head_d = np.linalg.norm(c - np.array([43.83, -9.33, 83.61]), axis=1)
anch2 = {4: mb & ((x > 63) | ((y > 6) & (zz > 50)) | (zz > 99) | ((head_d > 17) & (zz > 86) & (x > 44))),
         5: mb & (y < 2) & (((x < 54) & (zz < 86)) | (head_d < 14.4))}
anch2[4] &= ~anch2[5]
person[mb] = solve(mb, [4, 5], anch2)[mb]

# islands: a person's surface patch cut off from that person's main piece joins the person around it
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
for _ in range(3):
    same = person[fa] == person[fb]
    nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))),
                                    directed=False)
    ca = np.bincount(comp, weights=area, minlength=nc)
    main = np.zeros(nc, bool)
    for p_ in range(6):
        cs = np.unique(comp[person == p_]); main[cs[np.argmax(ca[cs])]] = True
    d = ~same; a_, b_ = fa[d], fb[d]
    rows = np.r_[comp[a_], comp[b_]]; nb = np.r_[person[b_], person[a_]]; ln = np.r_[L[d], L[d]]
    k = ~main[rows]
    M = coo_matrix((ln[k], (rows[k], nb[k])), shape=(nc, 6)).toarray()
    isl = ~main[comp] & (M[comp].sum(1) > 0)
    if not isl.any():
        break
    print(f"islands reassigned: {len(np.unique(comp[isl]))} patches, {area[isl].sum():.0f} mm2")
    person = np.where(isl, M.argmax(1)[comp], person)
np.save(H / "person.npy", person.astype(np.int8))
names = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
for p in range(6):
    s = person == p
    print(f"{names[p]:8s} {s.sum():8d} faces {area[s].sum():8.0f} mm2  x {x[s].min():6.1f}..{x[s].max():6.1f}  z {zz[s].min():5.1f}..{zz[s].max():5.1f}")
# contact length between people
for a_ in range(6):
    for b_ in range(a_ + 1, 6):
        m = ((person[fa] == a_) & (person[fb] == b_)) | ((person[fa] == b_) & (person[fb] == a_))
        if m.any():
            print(f"  contact {names[a_]}-{names[b_]}: {L[m].sum():.1f} mm of seam")

import glb_check as g
PAL = np.array([[120, 120, 120], [200, 40, 40], [240, 240, 240], [240, 140, 170], [150, 90, 40], [60, 140, 220]], float)
Cv = np.zeros((len(V), 3))
for k in range(3):
    Cv[F[:, k]] = PAL[person]
ims = g.render(V, F, Cv, [0, 90, 180, 270], size=900)
g.strip(ims, ["people: grey grandpa, red grandma, white dad, pink girl, brown mom, blue boy", "right", "back", "left"],
        H / "seg_people.png")
