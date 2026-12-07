"""color_r1 stage 5: body designs the texture got wrong (brief: "design it from the front border, not the smear").
  1. HIS STOLE over his right shoulder and down his back: the texture made the whole band gold (one gold piece, z
     >= 125, behind his shoulder line).  Designed like the front: green with a gold border BORDER mm wide along every
     edge of the band, cut conformingly (face_trace.cut_split on the distance to the band's outline).
  2. HIS KURTA HEM at the back: gold in the texture (Tripo's invention; the art's kurta is plain white, the front hem
     is white) -> white.  Gold faces of his lower back piece above HEM_Z.
usage: s5_body.py in.npz out.npz"""
import sys, json
sys.path.insert(0, "projects/couple_green_saree/color_r1"); sys.path.insert(0, "scripts")
import numpy as np, job, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from face_trace import cut_split

BORDER, HEM_Z = 1.5, 61.0
z = dict(np.load(sys.argv[1]))
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
par = z["parent"].astype(np.int64); prot = z["protect"].astype(bool); per = z["person"].astype(np.int8)
fr = json.load(open("projects/couple_green_saree/color_r1/work/frames.json"))["groom"]
o, N = np.asarray(fr["origin"]), np.asarray(fr["normal"])


def gold_pieces(V, F, L, per):
    _, area = meshops.face_normals_areas(V, F)
    fa, fb, _ = meshops.face_adjacency(F, len(V))
    m = (L == job.GOLD) & (per == 0)
    k = m[fa] & m[fb]
    n, cl = connected_components(coo_matrix((np.ones(k.sum()), (fa[k], fb[k])), shape=(len(F), len(F))), directed=False)
    cl[~m] = -1
    A = np.bincount(cl[m], weights=area[m], minlength=n)
    return cl, A, area


c = V[F].mean(1); d = (c - o) @ N
cl, A, area = gold_pieces(V, F, L, per)
# 1. stole band: the big gold piece of his from z > 160 down to z 110-135 behind his shoulder (depth < -15); the
#    bead chains also reach behind the neck but stop above z 135
cand = [i for i in np.argsort(-A)[:8] if A[i] > 100]
band_id = None
for i in cand:
    s = cl == i
    if c[s, 2].max() > 160 and d[s].min() < -15 and 110 < c[s, 2].min() < 135:
        band_id = i; break
assert band_id is not None
band = cl == band_id
print(f"stole band piece: {A[band_id]:.1f} mm2, z {c[band, 2].min():.1f}-{c[band, 2].max():.1f}")
bv = np.unique(F[band]); ov = np.unique(F[~band])
edge_v = np.intersect1d(bv, ov)
dist = np.full(len(V), np.nan)
dist[bv] = cKDTree(V[edge_v]).query(V[bv])[0]
s = dist - BORDER
s[edge_v] = -BORDER                        # outline vertices stay on the gold side
V, F, (L, par, prot, per, band), ncut = cut_split(V, F, s, [L, par, prot, per, band])
s = np.r_[s, np.full(len(V) - len(s), 0.0)]
# new vertices lie on the zero level; a face is interior when its vertices' mean field > 0
sf = np.nan_to_num(s, nan=-1)[F].mean(1)
inner = band & (sf > 1e-6)
L[inner] = job.GREEN
_, area = meshops.face_normals_areas(V, F)
print(f"stole band: {ncut} faces cut; {area[inner].sum():.1f} mm2 -> green, gold border {area[band & ~inner].sum():.1f} mm2")
# 2. kurta back hem
c = V[F].mean(1); d = (c - o) @ N
cl, A, area = gold_pieces(V, F, L, per)
low = [i for i in np.argsort(-A)[:6] if A[i] > 500]
hem = np.zeros(len(F), bool)
for i in low:
    s_ = cl == i
    if c[s_, 2].max() > HEM_Z and c[s_, 2].max() < 80 and d[s_].max() < 0:
        hem |= s_ & (c[:, 2] > HEM_Z)
L[hem] = job.WHITE
print(f"kurta back hem gold -> white: {hem.sum()} faces, {area[hem].sum():.1f} mm2")
# 3. HIS KURTA SIDE next to her: the texture painted the saree's green on his left kurta side from the armpit to the
#    hem (no slit in the sculpt there; his right-side slit with the dhoti inside is real and kept).  His green piece
#    that touches her part and rises above z 120 -> white above KURTA_Z (below it is the dhoti under the hem).
KURTA_Z = 70.0
_, area = meshops.face_normals_areas(V, F)
fa, fb, _ = meshops.face_adjacency(F, len(V))
m = (L == job.GREEN) & (per == 0) & (c[:, 2] > 60)
k = m[fa] & m[fb]
n_, cl = connected_components(coo_matrix((np.ones(k.sum()), (fa[k], fb[k])), shape=(len(F), len(F))), directed=False)
cl[~m] = -1
cross = (per[fa] != per[fb])
side = np.zeros(len(F), bool)
for i in np.unique(cl[m]):
    s_ = cl == i
    if c[s_, 2].max() > 120 and (cross & (s_[fa] | s_[fb])).sum() > 50:
        side |= s_ & (c[:, 2] > KURTA_Z)
L[side] = job.WHITE
print(f"his kurta side green -> white: {side.sum()} faces, {area[side].sum():.1f} mm2")
z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), parent=par.astype(np.int32),
         protect=prot, person=per)
np.savez(sys.argv[2], **z)
