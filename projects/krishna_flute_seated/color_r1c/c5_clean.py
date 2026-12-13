"""r1c c5 (row 4 + brow leftovers): head pieces (z > 70) of skin / black -> the neighbour label owning the LONGEST shared
edge (true edge lengths), 4 passes:
  specks  : area < 0.5 mm2
  slivers : area < 1.5 mm2, width 2A/perimeter < 0.30 mm, perimeter >= 0.6 mm (hair_edge_score: < 0.25 mm, >= 0.8)
  brow    : black pieces < 3 mm2 within 1.2 mm of a brow design (c2_design.npz, front grid) that are not the brow
            itself (largest black piece per side) -> skin (r1b ragged tail bits, inner-end fleck)
White pieces never move; a piece only takes skin / black / white; pieces touching white take white only if they are skin
(the strip between lash and sclera).  in work/IN (default c4.npz) -> work/c5.npz"""
import sys, os, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
IN = os.environ.get("IN", "c4.npz")
OUT = os.environ.get("OUT", "c5.npz")
z, V, F, L = r.load(r.WB / IN); n = len(F); A = r.job.areas(V, F); c = V[F].mean(1); a, b, hh = r.abh(c)
fa, fb, ev = meshops.face_adjacency(F, len(V)); el = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
head = c[:, 2] > 70
d2 = np.load(r.WB / "c2_design.npz"); brow2d = d2["brow"]
from scipy import ndimage as ndi
bz = ndi.binary_dilation(brow2d, iterations=int(1.2 * 40))
PPM, W = 40, brow2d.shape[0]
xi = np.round((a - (0.0 - 15.0)) * PPM).astype(int); yi = np.round(((-3.0 + 15.0) - b) * PPM).astype(int)
inb = (xi >= 0) & (yi >= 0) & (xi < W) & (yi < W) & (hh > -6)
inbrowz = np.zeros(n, bool); inbrowz[inb] = bz[yi[inb], xi[inb]]
info = {"passes": []}
for it in range(4):
    same = L[fa] == L[fb]
    nc, cp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
    ca = np.bincount(cp, A, nc); cl = np.zeros(nc, np.int64); cl[cp] = L
    d = ~same
    w6 = np.zeros((nc, 6)); np.add.at(w6, (cp[fa[d]], L[fb[d]]), el[d]); np.add.at(w6, (cp[fb[d]], L[fa[d]]), el[d])
    per = w6.sum(1); width = 2 * ca / np.maximum(per, 1e-9)
    hd = np.zeros(nc, bool); np.logical_or.at(hd, cp, head)
    inbz = np.zeros(nc, bool); np.logical_or.at(inbz, cp, inbrowz)
    # main brow pieces: largest black piece inside the brow zone per side
    mainb = np.zeros(nc, bool)
    for sg in (-1, 1):
        ks = np.unique(cp[inbrowz & (L == r.BLACK) & (np.sign(a) == sg)])
        if len(ks): mainb[ks[np.argmax(ca[ks])]] = True
    t = w6.copy(); t[:, [r.GOLD, r.YELLOW, r.GREEN]] = 0
    t[cl == r.BLACK, r.WHITE] = 0                    # black pieces never become white
    tgt = np.argmax(t, 1)
    sk = np.isin(cl, [r.SKIN, r.BLACK]) & hd & (t.max(1) > 0) & (tgt != cl)
    speck = sk & (ca < 0.5)
    sliver = sk & (ca < 1.5) & (width < 0.30) & (per >= 0.6)
    brow = hd & inbz & (cl == r.BLACK) & ~mainb & (ca < 5.0)
    # black blob on the hand by the chin (since r1: 2.0 mm2, only skin round it, a < -4, b < -8)
    cxa = np.bincount(cp, A * a, nc) / np.maximum(ca, 1e-12); cxb = np.bincount(cp, A * b, nc) / np.maximum(ca, 1e-12)
    handb = hd & (cl == r.BLACK) & (ca < 3.0) & (cxa < -4) & (cxb < -8) & (w6[:, r.SKIN] > 0.98 * w6.sum(1))
    brow |= handb
    tgt[brow] = r.SKIN
    sel = speck | sliver | brow
    if not sel.any(): break
    m = sel[cp]
    info["passes"].append({"specks": int(speck.sum()), "slivers": int((sliver & ~speck).sum()), "brow_bits": int(brow.sum()), "hand_blobs": int(handb.sum()),
                           "mm2": round(float(A[m].sum()), 3)})
    L[m] = tgt[cp[m]]
z["l"] = L.astype(np.uint8); np.savez(r.WB / OUT, **z)
json.dump(info, open(r.WB / (OUT.replace(".npz", "") + "_clean.json"), "w"), indent=1); print(json.dumps(info))
