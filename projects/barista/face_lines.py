"""Remove thin hair-colour lines from the face skin (user, 2026-11-17: "check pixel by pixel").

Tripo's texture has dark crease shading in the face wrinkles; the colour cut put thin streaks of it in the
silver (hair) slot. Silver above z 117 is hair, so the black-hair files print them as black lines in the skin.
They are joined to the hair region, so a small-component filter misses them. A morphological opening of the
silver slot (3 rings in, 3 rings out) deletes anything thinner than ~0.3 mm and restores thick shapes (hair,
brows, moustache). Only the front of the face below the hairline changes; deleted faces become skin when skin
is the majority around them.
Run after fix_eye.py (which rewrites labels.npy from labels_before_eyefix.npy); then variants.py.
"""
import numpy as np
from pathlib import Path
from scipy.sparse import coo_matrix
JOB = Path(__file__).resolve().parent
d = np.load(JOB/'mesh_tripo_fixed.npz'); v, f = d['v'], d['f']; lab = np.load(JOB/'labels.npy')
cen = v[f].mean(1)
SILVER, SKIN = 5, 4
idx = np.nonzero((cen[:,2] > 117) & (cen[:,2] < 146))[0]; sub = f[idx]; n = len(idx)
e = np.concatenate([sub[:,[0,1]], sub[:,[1,2]], sub[:,[2,0]]]); e.sort(1); fid = np.tile(np.arange(n), 3)
o = np.lexsort((e[:,1], e[:,0])); es = e[o]; same = (es[1:] == es[:-1]).all(1)
a, b = fid[o][:-1][same], fid[o][1:][same]
A = coo_matrix((np.ones(len(a)*2), (np.r_[a, b], np.r_[b, a])), shape=(n, n)).tocsr()
deg = np.asarray(A.sum(1)).ravel()
sil = lab[idx] == SILVER
cur = sil.copy()
for _ in range(3): cur = cur & (A @ (~cur).astype(float) == 0)          # erode
for _ in range(3): cur = sil & ((A @ cur.astype(float) > 0) | cur)        # dilate back, inside original
removed = sil & ~cur
# front of the face, below the hairline: skin-dominated neighbourhood (4 rings)
skin = (lab[idx] == SKIN).astype(float); s = skin.copy()
for _ in range(4): s = np.maximum(s, (A @ s) / np.maximum(deg, 1))
front = cen[idx,1] < 4
cand = removed & front
nb_skin = (A @ skin) / np.maximum(deg, 1)
# repeat: faces deep inside a removed line see silver neighbours first
change = np.zeros(n, bool); L = lab[idx].copy()
for _ in range(6):
    skin_now = (L == SKIN).astype(float); frac = (A @ skin_now) / np.maximum(deg, 1)
    c = cand & ~change & (frac > 0) & (L == SILVER)
    L[c] = SKIN; change |= c
lab[idx] = L
# second pass, by distance: silver faces where >60% of the face area within 0.6 mm is skin are lines in the
# skin (creases), not hair edges or brows (hair/brow boundary faces see ~50% skin at most)
from scipy.spatial import cKDTree
import sys; sys.path.insert(0, str(JOB.parents[1]/'scripts')); import meshutil
area = meshutil.face_areas(v, f)
hs = idx[lab[idx] != 99]; tree = cKDTree(cen[hs])
silv = hs[lab[hs] == SILVER]
nbrs = tree.query_ball_point(cen[silv], 0.6)
frac2 = np.array([area[hs[q]][lab[hs[q]] == SKIN].sum() / area[hs[q]].sum() for q in nbrs])
line = silv[(frac2 > 0.6) & (cen[silv,1] < 4)]
lab[line] = SKIN
print('distance pass: %d more silver faces -> skin' % len(line))
# third pass: keep silver only where it belongs to a THICK shape (hair, brows, moustache survive a 4-ring
# erosion) or lies within 0.4 mm of one; every other silver face on the front of the head is a crease
# fragment -> skin. Pixel check after pass 2 still found 2,192 such fragments on the cheeks and by the ears.
L = lab[idx]; sil = L == SILVER; core = sil.copy()
for _ in range(4): core = core & (A @ (~core).astype(float) == 0)
# keep only LARGE thick shapes: dense crease clusters can survive the erosion too, but their cores are tiny
from scipy.sparse.csgraph import connected_components
m_ = core[a] & core[b]
Gc = coo_matrix((np.ones(m_.sum()), (a[m_], b[m_])), shape=(n, n))
_, cid = connected_components(Gc, directed=False)
carea = np.bincount(cid[core], weights=area[idx][core], minlength=cid.max()+1)
core = core & (carea[cid] >= 1.0)
print('large thick cores: %d components' % int((carea >= 1.0).sum()))
core_f = idx[core]
dcore, _ = cKDTree(cen[core_f]).query(cen[idx[sil]], distance_upper_bound=0.4)
far = idx[sil][np.isinf(dcore)]                       # whole head band: ears and sides too
lab[far] = SKIN
print('thick-shape pass: %d silver fragments -> skin (thick cores: %d faces)' % (len(far), len(core_f)))
# fourth pass (front of the face only, y < 2): hair colour survives only where it is part of the 3-ring
# OPENED silver and that opened shape is > 1 mm2. Wisps hanging off brow / hairline / moustache edges
# (within 0.4 mm of a core, so pass 3 kept them) go to skin. Sides and back of the head are untouched: hair
# there has skin-coloured grooves and an opening would eat real strands.
L = lab[idx]; sil = L == SILVER; op = sil.copy()
for _ in range(3): op = op & (A @ (~op).astype(float) == 0)
for _ in range(3): op = sil & ((A @ op.astype(float) > 0) | op)
m_ = op[a] & op[b]
_, oid = connected_components(coo_matrix((np.ones(m_.sum()), (a[m_], b[m_])), shape=(n, n)), directed=False)
oarea = np.bincount(oid[op], weights=area[idx][op], minlength=oid.max()+1)
keep = op & (oarea[oid] >= 1.0)
wisp = idx[sil & ~keep & (cen[idx,1] < 2)]
lab[wisp] = SKIN
print('edge-wisp pass (front): %d faces -> skin' % len(wisp))
# fifth pass: crease lines on the outer cheeks / jaw are joined to the sideburns, so passes 3-4 counted them
# as hair. Hair and moustache keep only their 8-ring OPENING (shapes > ~2 mm wide); brows keep the 4-ring one.
# A removed face goes to skin only if it lies within 0.4 mm of the MAIN face-skin component: skin grooves
# inside the hair are small separate skin islands, so real strands between them are never touched.
L = lab[idx]; sil = L == SILVER
def opening(mask, k):
    o_ = mask.copy()
    for _ in range(k): o_ = o_ & (A @ (~o_).astype(float) == 0)
    for _ in range(k): o_ = mask & ((A @ o_.astype(float) > 0) | o_)
    return o_
op4, op8 = opening(sil, 4), opening(sil, 8)
m_ = op4[a] & op4[b]
_, c4 = connected_components(coo_matrix((np.ones(m_.sum()), (a[m_], b[m_])), shape=(n, n)), directed=False)
a4 = np.bincount(c4[op4], weights=area[idx][op4], minlength=c4.max()+1)
brow = op4 & (a4[c4] >= 1.0) & (a4[c4] < 20.0)          # the two brows (~2-5 mm2); hair ~2000, moustache ~60
keep = op8 | brow
sk = L == SKIN; m_ = sk[a] & sk[b]
_, cs = connected_components(coo_matrix((np.ones(m_.sum()), (a[m_], b[m_])), shape=(n, n)), directed=False)
cs_area = np.bincount(cs[sk], weights=area[idx][sk], minlength=cs.max()+1)
main = sk & (cs == np.argmax(np.where(np.arange(len(cs_area)) >= 0, cs_area, 0)))
cand = np.nonzero(sil & ~keep)[0]
dm, _ = cKDTree(cen[idx[main]]).query(cen[idx[cand]], distance_upper_bound=0.4)
crease = idx[cand[np.isfinite(dm)]]
lab[crease] = SKIN
print('sideburn-crease pass: %d faces -> skin (main skin %.0f mm2)' % (len(crease), cs_area.max()))
print('silver faces removed by opening: %d; changed to skin on the face: %d' % (removed.sum(), change.sum()))
np.save(JOB/'labels.npy', lab)
