"""Customer 2026-11-28 (after seeing the print): "I told you to remove that bracelet" / owner "remove the bracelet
completely". The bead bracelet on the baby's raised wrist is cut out of the SHAPE, not repainted:
  1. every face in a slab across the wrist (beads + the wrist under them) is deleted;
  2. the two open wrist rims are bridged with a lofted tube (rims matched by arc length, so non-star rims are fine);
  3. leftover bead fragments outside the slab (now loose) are dropped;
  4. the new vertices (+ one ring of old ones) are faired with a bi-Laplacian, everything else fixed, so the wrist runs
     smoothly from the forearm into the hand. New faces are skin.
env H (slab half-width along the arm, mm), RMAX (radius limit). in/out: env IN (cs_r4.npz) OUT (cs_r5.npz)"""
import os, numpy as np, trimesh
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve
from scipy.sparse.csgraph import connected_components
H = float(os.environ.get('H', '3.6')); RMAX = float(os.environ.get('RMAX', '9.5'))
z = np.load(os.environ.get('IN', 'cs_r4.npz')); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
m = trimesh.Trimesh(V, F, process=False); c = m.triangles_center; a_, b_ = m.face_adjacency.T; n = len(F)
BEADS = np.array([(1.6, -36.8, 55.6), (-0.8, -32.5, 53.4), (6.2, -37.0, 58.6), (9.8, -33.1, 60.7), (9.6, -27.1, 60.2), (2.9, -25.9, 55.4)])
C = BEADS.mean(0); ax = np.linalg.svd(BEADS - C)[2][2]
if ax @ np.array([-1, 0, 1]) < 0: ax = -ax                     # forearm -> hand
e1 = np.cross(ax, [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
t = (c - C) @ ax; r = np.linalg.norm((c - C) - np.outer(t, ax), axis=1)
slab = (np.abs(t) < H) & (r < RMAX); k = slab[a_] & slab[b_]
comp = connected_components(coo_matrix((np.ones(k.sum()), (a_[k], b_[k])), shape=(n, n)), directed=False)[1]
cut = slab & np.isin(comp, np.unique(comp[slab & np.isin(L, [1, 2, 3]) & (r < 8.0)]))
print('axis', ax.round(3), 'centre', C.round(2), '| deleting %d faces (%.1f mm2)' % (cut.sum(), m.area_faces[cut].sum()))
F2, L2 = F[~cut], L[~cut]
de = np.r_[F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]
E = np.sort(de, 1); ue, cnt = np.unique(E, axis=0, return_counts=True); bset = set(map(tuple, ue[cnt == 1]))
nxt = {int(v): int(u) for u, v in de if (min(u, v), max(u, v)) in bset}
loops, seen = [], set()
for s in nxt:
    if s in seen: continue
    lp = [s]; seen.add(s); x = nxt[s]
    while x != s: lp.append(x); seen.add(x); x = nxt[x]
    loops.append(np.array(lp))
rmaxs = [np.linalg.norm((V[l] - C) - np.outer((V[l] - C) @ ax, ax), axis=1).max() for l in loops]
wrist = sorted([loops[i] for i in np.argsort(rmaxs)[:2]], key=lambda l: ((V[l] - C) @ ax).mean())
print('loops', [len(l) for l in loops], '-> wrist rims', [len(l) for l in wrist])
def prep(lp):                                    # orient by increasing angle, start near angle 0, arc-length parameter
    q = V[lp] - V[lp].mean(0); th = np.unwrap(np.arctan2(q @ e2, q @ e1))
    if th[-1] - th[0] < 0 and np.r_[np.diff(th), 0].sum() < 0: lp = lp[::-1]
    q = V[lp] - V[lp].mean(0); th = np.arctan2(q @ e2, q @ e1); lp = np.roll(lp, -int(np.argmin(np.abs(th))))
    P = V[lp]; seg = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1); u = np.r_[0, np.cumsum(seg)[:-1]] / seg.sum()
    return lp, u, P
lA, uA, PA = prep(wrist[0]); lB, uB, PB = prep(wrist[1])
N = max(len(lA), len(lB)); uj = (np.arange(N) + 0.5) / N
def at(P, u, q):
    Pc = np.vstack([P, P[:1]]); uc = np.r_[u, 1.0]; return np.stack([np.interp(q, uc, Pc[:, d]) for d in range(3)], 1)
QA, QB = at(PA, uA, uj), at(PB, uB, uj)
gap = np.linalg.norm(QB - QA, axis=1).mean(); K = max(3, int(np.ceil(gap / 0.25)))
print('gap %.2f mm -> %d rings x %d' % (gap, K - 1, N))
rings, newV = [], []
for kk in range(1, K):
    s = kk / K; rings.append(len(V) + (kk - 1) * N + np.arange(N)); newV.append((1 - s) * QA + s * QB)
V2 = np.vstack([V] + newV)
def zipper(la, ua, lb, ub):
    out = []; i = j = 0; na, nb = len(la), len(lb)
    while i < na or j < nb:
        ta = ua[i + 1] if i + 1 < na else 1 + ua[0]; tb = ub[j + 1] if j + 1 < nb else 1 + ub[0]
        if j >= nb or (i < na and ta <= tb): out.append((la[i % na], la[(i + 1) % na], lb[j % nb])); i += 1
        else: out.append((la[i % na], lb[(j + 1) % nb], lb[j % nb])); j += 1
    return out
newF = zipper(lA, uA, rings[0], uj)
for kk in range(len(rings) - 1): newF += zipper(rings[kk], uj, rings[kk + 1], uj)
newF = np.array(newF + zipper(rings[-1], uj, lB, uB), np.int64)
old_de = set(map(tuple, de.tolist()))
if sum((int(u), int(v)) in old_de for u, v in np.r_[newF[:, [0, 1]], newF[:, [1, 2]], newF[:, [2, 0]]]): newF = newF[:, ::-1]
F3 = np.vstack([F2, newF]); L3 = np.r_[L2, np.zeros(len(newF), int)]
m3 = trimesh.Trimesh(V2, F3, process=False)
# drop loose bead fragments (everything not in the main body)
fc = connected_components(coo_matrix((np.ones(len(m3.face_adjacency)), m3.face_adjacency.T), shape=(len(F3),) * 2), directed=False)[1]
main = fc == np.bincount(fc).argmax(); print('dropped loose fragments: %d faces' % (~main).sum())
F3, L3 = F3[main], L3[main]
used = np.zeros(len(V2), bool); used[F3.ravel()] = True; remap = -np.ones(len(V2), np.int64); remap[used] = np.arange(used.sum())
V3 = V2[used].copy(); F3 = remap[F3]; nv = len(V3)
isnew = np.zeros(nv, bool); isnew[remap[len(V):]] = True
rim = np.zeros(nv, bool); rim[remap[np.r_[lA, lB]]] = True
ring1 = np.zeros(nv, bool); ring1[F3[np.isin(F3, np.flatnonzero(rim)).any(1)].ravel()] = True
free = np.flatnonzero(isnew | rim | ring1)
m3 = trimesh.Trimesh(V3, F3, process=False); e = m3.edges_unique
W = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(nv, nv)).tocsr()
Lp = (diags(np.asarray(W.sum(1)).ravel()) - W).tocsr(); L2m = (Lp @ Lp).tocsr()
fixed = np.setdiff1d(np.arange(nv), free); Am = L2m[free][:, free].tocsc(); Bm = L2m[free][:, fixed]
for d in range(3): V3[free, d] = spsolve(Am, -(Bm @ V3[fixed, d]))
m4 = trimesh.Trimesh(V3, F3, process=False)
E4 = np.sort(np.r_[F3[:, [0, 1]], F3[:, [1, 2]], F3[:, [2, 0]]], 1); _, c4 = np.unique(E4, axis=0, return_counts=True)
fn = m4.face_normals[len(F3) - len(newF):]; print('new tube: %d faces, min area %.5f mm2' % (len(newF), m4.area_faces[-len(newF):].min()))
print('faces %d -> %d | edges not shared by 2: %d | winding ok %s | watertight %s | bodies %d | volume %.1f -> %.1f mm3' % (
    n, len(F3), (c4 != 2).sum(), m4.is_winding_consistent, m4.is_watertight, m4.body_count, m.volume, m4.volume))
assert (c4 != 2).sum() == 0 and m4.is_watertight and m4.body_count == 1
np.savez(os.environ.get('OUT', 'cs_r5.npz'), v=V3, f=F3.astype(np.int32), l=L3.astype('u1'))
