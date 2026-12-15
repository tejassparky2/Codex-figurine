"""face3: paint the sculpted hair WALL (skin-labelled faces on the raised hair edge next to the hair) as hair.
Owner circle 2026-12-15: pale skin rim along the whole hairline. Wall = skin face within DMAX mm of the hair whose
normal deviates > TDEG from the surface normal smoothed over ~SR mm, grown from the hair boundary only.
usage: hair_wall.py in.npz out.npz [DMAX TDEG SR] [--dbg]"""
import sys, time
from pathlib import Path
import numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
H = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(H))
import v8
a = [x for x in sys.argv[1:] if not x.startswith("--")]; DBG = "--dbg" in sys.argv
src, dst = a[0], a[1]
DMAX = float(a[2]) if len(a) > 2 else 0.8; TDEG = float(a[3]) if len(a) > 3 else 30; SR = float(a[4]) if len(a) > 4 else 1.2
t0 = time.time()
z = dict(np.load(src)); V = z["v"]; F = z["f"]; L = z["l"].copy(); PROT = z.get("protect")
hd = v8.heads()["bride"]; o = np.asarray(hd["origin"]); U = np.asarray(hd["up"]); N0 = np.asarray(hd["normal"])
C = V[F].mean(1)
head = np.linalg.norm(C - o, axis=1) < 16
# hair = biggest black component in the head (brows/lashes are separate)
fi = np.where(head)[0]; sub = np.zeros(len(F), bool); sub[fi] = True
E = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1).reshape(-1, 2), 1)
fid = np.repeat(np.arange(len(F)), 3)
key = E[:, 0] * len(V) + E[:, 1]; order = np.argsort(key); ks = key[order]
same = np.where(ks[1:] == ks[:-1])[0]; fa = fid[order][same]; fb = fid[order][same + 1]   # face adjacency pairs
blk = (L == 1) & head
m = blk[fa] & blk[fb]
G = sp.coo_matrix((np.ones(m.sum()), (fa[m], fb[m])), shape=(len(F), len(F)))
nc, comp = connected_components(G, directed=False)
cs = np.bincount(comp[blk], minlength=nc); hairc = np.argmax(cs); hair = blk & (comp == hairc)
print("hair faces", hair.sum(), "black comps", (cs > 0).sum())
# smoothed vertex normals over the head
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); area = np.linalg.norm(fn, axis=1) / 2
fnu = fn / np.maximum(2 * area, 1e-12)[:, None]
vn = np.zeros_like(V)
for k in range(3): np.add.at(vn, F[fi, k], fn[fi])
vin = np.unique(F[fi]); 
ev = np.concatenate([F[fi][:, [0, 1]], F[fi][:, [1, 2]], F[fi][:, [2, 0]]])
A = sp.coo_matrix((np.ones(len(ev) * 2), (np.r_[ev[:, 0], ev[:, 1]], np.r_[ev[:, 1], ev[:, 0]])), shape=(len(V), len(V))).tocsr()
A.data[:] = 1; deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
P = sp.diags(1 / deg) @ A
el = np.median(np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)); it = int(min(1500, (SR / el) ** 2))
print("edge %.3f mm, %d smoothing iters" % (el, it))
s = vn / np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
for _ in range(it): s = P @ s
s /= np.maximum(np.linalg.norm(s, axis=1), 1e-12)[:, None]
fs = s[F].mean(1); fs /= np.maximum(np.linalg.norm(fs, axis=1), 1e-12)[:, None]
dev = np.degrees(np.arccos(np.clip((fnu * fs).sum(1), -1, 1)))
# skin near the hair, upper face only (above the eyes, not the face centre below the brows)
hb = np.unique(np.r_[fa[hair[fa] & (L[fb] == 0)], fb[hair[fb] & (L[fa] == 0)]])
d, _ = cKDTree(C[hb]).query(C, distance_upper_bound=DMAX + 0.01)
upz = (C - o) @ U
cand = head & (L == 0) & (d <= DMAX) & (dev > TDEG) & (upz > 0.5)
if PROT is not None: cand &= ~PROT
# grow from the hair boundary through candidates only
seed = cand & (d < 0.12)
mm = cand[fa] & cand[fb]
G2 = sp.coo_matrix((np.ones(mm.sum()), (fa[mm], fb[mm])), shape=(len(F), len(F)))
nc2, c2 = connected_components(G2, directed=False)
keep = np.isin(c2, np.unique(c2[seed])) & cand
# fill skin pockets fully enclosed by hair+new (<0.3 mm2)
L2 = L.copy(); L2[keep] = 1
sk = (L2 == 0) & head; m3 = sk[fa] & sk[fb]
G3 = sp.coo_matrix((np.ones(m3.sum()), (fa[m3], fb[m3])), shape=(len(F), len(F)))
nc3, c3 = connected_components(G3, directed=False)
ca = np.bincount(c3[sk], weights=area[sk], minlength=nc3)
pocket = sk & (ca[c3] < 0.3) & (upz > 0.5)
L2[pocket] = 1
# majority smoothing of the new skin|hair edge (kills streaks narrower than ~2R, keeps a clean line)
R = float([x.split("=")[1] for x in sys.argv if x.startswith("--smooth=")][0]) if any(x.startswith("--smooth=") for x in sys.argv) else 0.15
band = head & ((L == 0) | (L == 1)) & (d <= DMAX + 0.4) & (upz > 0.5) & ~hair
if PROT is not None: band &= ~PROT
bi = np.where(band)[0]; T = cKDTree(C[bi])
for _ in range(3):
    nb = T.query_ball_point(C[bi], R, workers=-1)
    lb = (L2[bi] == 1).astype(np.float32); wa = area[bi]
    frac = np.array([(lb[n] * wa[n]).sum() / max(wa[n].sum(), 1e-12) for n in nb])
    new = np.where(frac > 0.5, 1, 0); L2[bi] = new
# skin islands left between hair strands after smoothing: fill when enclosed (< POCK mm2), then smooth once more
POCK = float([x.split("=")[1] for x in sys.argv if x.startswith("--pocket=")][0]) if any(x.startswith("--pocket=") for x in sys.argv) else 2.5
for rnd in range(2):
    sk = (L2 == 0) & head; m3 = sk[fa] & sk[fb]
    G3 = sp.coo_matrix((np.ones(m3.sum()), (fa[m3], fb[m3])), shape=(len(F), len(F)))
    nc3, c3 = connected_components(G3, directed=False)
    ca = np.bincount(c3[sk], weights=area[sk], minlength=nc3)
    near = np.zeros(nc3, bool); near[np.unique(c3[sk & (d <= DMAX + 0.6)])] = True
    pk = sk & (ca[c3] < POCK) & near[c3] & (upz > 0.5)
    if PROT is not None: pk &= ~PROT
    L2[pk] = 1; print("pocket round %d: %.2f mm2" % (rnd, area[pk].sum()))
    nb = T.query_ball_point(C[bi], R, workers=-1)
    lb = (L2[bi] == 1).astype(np.float32); wa = area[bi]
    L2[bi] = np.where(np.array([(lb[n] * wa[n]).sum() / max(wa[n].sum(), 1e-12) for n in nb]) > 0.5, 1, 0)
ch = L2 != L
print("wall faces %d  %.2f mm2; pockets %.3f mm2; total changed %.2f mm2 (%.0f s)" % (keep.sum(), area[keep].sum(), area[pocket].sum(), area[ch].sum(), time.time() - t0))
if DBG:
    L2 = L.copy(); L2[keep | pocket] = 5
z["l"] = L2; np.savez(dst, **z)
