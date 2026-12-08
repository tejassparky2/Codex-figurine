"""b15: smooth + fully coloured edges (owner 2026-12-08, Orca close-ups: "Checker not detecting not smooth and not
colored fully properly"; circles on the boy's teeth edges, the boy's forehead hairline spikes/flecks, the dad's eye
corners, and on our render: the skin sliver between the dad's lash and iris, the lash ends at the inner corners).
Label-only steps first, then PROVEN C5 csmooth (couple r7 csmooth.smooth_line: Gaussian along arc length, conforming
watertight cut) with a small sigma that removes the triangle-scale sawtooth and keeps the clay shape (crown scallops,
curl tips, eye corners).
  1. specks: same-label pieces < SPECK mm2 inside each zone -> the neighbour label (r6.clean_specks)
  2. eye gaps: dad skin faces with a black face ABOVE (head up) and a black/white face BELOW within GAP mm -> the
     nearest of those labels (lash|iris sliver, lash end|sclera corner)
  3. csmooth per zone and label pair (sigma below), protect mask ignored (these ARE the designed edges), artefact 0.3
usage: b15_edges.py in.npz out.npz"""
import sys, json, time
sys.path.insert(0, "projects/couple_gown_sherwani/color_r7"); sys.path.insert(0, "scripts")
import numpy as np
from scipy.spatial import cKDTree
import csmooth, r6

SKIN, BLACK, WHITE = 0, 1, 2
SPECK, GAP = 0.08, 0.15
ZONES = {  # npz frame (= exported 3MF frame, turn -15 baked, soles cut)
    "boy_teeth": ((12.5, 26.5, -40, -25, 121.5, 129.5), [(WHITE, SKIN, 0.15)]),
    "boy_fringe": ((5, 35, -42, -20, 143, 152), [(BLACK, SKIN, 0.2)]),
    "dad_eyes": ((-37, -14, -38, -24, 149, 157.5), [(WHITE, SKIN, 0.18), (BLACK, SKIN, 0.18)]),
    "dad_hairline": ((-40, 6, -52, 12, 158.5, 182), [(BLACK, SKIN, 0.2)]),
    "dad_goatee": ((-34, -17, -40, -18, 127, 138), [(BLACK, SKIN, 0.2)]),
}
t0 = time.time()
z = dict(np.load(sys.argv[1])); nf0 = len(z["f"])
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
info = {}


def inbox(C, b):
    return (C[:, 0] > b[0]) & (C[:, 0] < b[1]) & (C[:, 1] > b[2]) & (C[:, 1] < b[3]) & (C[:, 2] > b[4]) & (C[:, 2] < b[5])


# 1. specks
C = V[F].mean(1)
for name, (bx, _) in ZONES.items():
    L0 = L.copy()
    L = r6.clean_specks(V, F, L, inbox(C, bx), None, SPECK, log=lambda *a: None)
    _, ar = r6.normals(V, F); info[f"{name}_specks_mm2"] = round(float(ar[L != L0].sum()), 4)
# 2. dad eye gaps: skin with the EYE black (lash+iris component, never the brow) above within GAP and eye black or
#    white below within GAP -> the nearest of those (lash|iris sliver, lash end|sclera wedge). 1st try (GAP 0.25, any
#    black above) painted the upper lid black up to the brow: discarded.
from scipy.sparse.csgraph import connected_components
m = json.load(open("projects/football_dad_son/intake/measure.json"))["heads"]["person1"]
t = np.radians(-15); Rz = np.array([[np.cos(t), np.sin(t), 0], [-np.sin(t), np.cos(t), 0], [0, 0, 1]])
up = np.array(m["up"]) @ Rz; up /= np.linalg.norm(up)
_, ar = r6.normals(V, F)
ez = inbox(C, ZONES["dad_eyes"][0]); gap_mm2 = 0.0
for _ in range(2):
    ids = np.flatnonzero(ez & (L == BLACK)); fa, fb = r6.adjacency(F[ids])
    import scipy.sparse as sp
    n, comp = connected_components(sp.coo_matrix((np.ones(len(fa)), (fa, fb)), shape=(len(ids),) * 2), directed=False)
    eyeb = np.zeros(len(F), bool)
    for key in ("eye_l", "eye_r"):
        ic = np.array(m[key]["iris"]) @ Rz + [0, 0, -1.0]
        eyeb[ids[comp == comp[np.argmin(np.linalg.norm(C[ids] - ic, axis=1))]]] = True
    good = np.flatnonzero(ez & (eyeb | (L == WHITE))); tr = cKDTree(C[good])
    sk = np.flatnonzero(ez & (L == SKIN)); new = {}
    for f, lst in zip(sk, tr.query_ball_point(C[sk], GAP)):
        if not lst:
            continue
        nn = good[lst]; h = (C[nn] - C[f]) @ up
        above = nn[(h > 0.02) & (L[nn] == BLACK)]; below = nn[h < -0.02]
        if len(above) and len(below):
            cand = np.r_[above, below]; new[f] = L[cand[np.argmin(np.linalg.norm(C[cand] - C[f], axis=1))]]
    for f, l in new.items():
        L[f] = l
    gap_mm2 += float(ar[list(new)].sum()) if new else 0.0
info["dad_eye_gap_filled_mm2"] = round(gap_mm2, 4)
# 2a. dad eyes: skin islands < 0.6 mm2 enclosed by lash / iris / sclera (the lash|iris sliver wider than GAP) -> neighbour
L0 = L.copy(); L = r6.clean_specks(V, F, L, ez, [SKIN], 0.6, log=lambda *a: None)
info["dad_eye_skin_islands_mm2"] = round(float(ar[L != L0].sum()), 4)
# 2c. dad eyes, FRONT view (owner circled it on our front render): skin seen between the eye black above (lash) and
#     eye black / white below within SAND px (0.26 mm at 116 px/mm) -> the label below. In 3D this strip is the socket
#     under the lid overhang (no black within 0.3 mm in 3D), so the 3D gap rule above cannot see it.
sys.path.insert(0, "projects/football_dad_son/color_r1"); import rv
SAND = 30
lk = rv.Look(V, F, L.astype(np.int16)); sand = {}
for key in ("eye_l", "eye_r"):
    ic = np.array(m[key]["iris"]) @ Rz + [0, 0, -1.0]
    im, _ = lk.ids(ic, 3.0, 15, 0, 700); im = np.asarray(im)
    lab = np.where(im >= 0, L[np.clip(im, 0, None)], -1); eb = np.where(im >= 0, eyeb[np.clip(im, 0, None)], False)
    H, W = im.shape
    for x in range(W):
        col = lab[:, x]; ecol = eb[:, x]
        for y in np.flatnonzero(col == SKIN):
            up_ = ecol[max(0, y - SAND):y]
            dn = col[y + 1:y + 1 + SAND]; dnz = np.flatnonzero((dn == BLACK) | (dn == WHITE))
            if up_.any() and len(dnz):
                f = im[y, x]; sand.setdefault(f, []).append(dn[dnz[0]])
for f, ls in sand.items():
    if ez[f]:
        L[f] = np.bincount(ls).argmax()
info["dad_eye_front_sandwich_mm2"] = round(float(ar[[f for f in sand if ez[f]]].sum()) if sand else 0.0, 4)
# 2d. dad eyes: ragged lash ends -> black<->skin vertex-ring majority (>= 0.65 by area, 2 passes). Never touches white
#     (a black|white mode filter made the iris ragged in b9).
import scipy.sparse as sp
ids = np.flatnonzero(ez & np.isin(L, [SKIN, BLACK]))
VR = sp.csr_matrix((np.ones(3 * len(ids)), (np.repeat(np.arange(len(ids)), 3), F[ids].ravel())), shape=(len(ids), len(V)))
FF = (VR @ VR.T).tocsr(); FF.data[:] = 1; Wt = FF @ sp.diags(ar[ids]); tot = np.asarray(Wt.sum(1)).ravel()
flip = 0.0
for _ in range(2):
    Li = L[ids]; wb = Wt @ (Li == BLACK).astype(float); ws = Wt @ (Li == SKIN).astype(float)
    toB = (Li == SKIN) & (wb >= 0.65 * tot); toS = (Li == BLACK) & (ws >= 0.65 * tot)
    L[ids[toB]] = BLACK; L[ids[toS]] = SKIN; flip += float(ar[ids[toB | toS]].sum())
info["dad_eye_lash_majority_mm2"] = round(flip, 4)
# 2b. boy fringe: black islands < 0.15 mm2 wholly on the forehead skin (broken curl-tip crumbs) -> skin
L0 = L.copy(); L = r6.clean_specks(V, F, L, inbox(C, ZONES["boy_fringe"][0]), [BLACK], 0.15, log=lambda *a: None)
info["boy_fringe_crumbs_mm2"] = round(float(ar[L != L0].sum()), 4)
# 3. csmooth
d = dict(v=V, f=F, l=L, cap=z["cap"].astype(bool), protect=z["protect"].astype(bool), src=np.arange(nf0, dtype=np.int64))
for name, (bx, pairs) in ZONES.items():
    for a, b, sig in pairs:
        c = d["v"][d["f"]].mean(1)
        fixed = d["cap"].copy()
        d, inf = csmooth.smooth_line(d, inbox(c, bx), a, b, sigma=sig, min_len=0.3, name=f"{name}_{a}{b}", keep_prot=False,
                                     fixed=fixed, artefact=0.3, speck=0.02, band=0.3, ramp=(0.06 if name == "dad_eyes" else None))
        info[f"{name}_{a}{b}"] = {k: v for k, v in inf.items() if k != "chains"}
src = d["src"]
for k in list(z):
    if k not in ("v", "f", "l", "protect", "cap") and np.ndim(z[k]) >= 1 and len(z[k]) == nf0:
        z[k] = z[k][src]
z.update(v=d["v"].astype(np.float32), f=d["f"].astype(np.int32), l=d["l"].astype(np.uint8),
         protect=d["protect"].astype(bool), cap=d["cap"].astype(bool))
np.savez(sys.argv[2], **z)
info["faces"] = [nf0, int(len(d["f"]))]; info["seconds"] = round(time.time() - t0, 1)
print(json.dumps(info, indent=1))
