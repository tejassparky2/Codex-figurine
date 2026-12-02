"""Where the old frame was joined to the face: after the owner cut the frames off, those joints are the black marks on
the nose (owner photo 2026-12-02: dad two diagonal lines beside the nose, mom an X on the bridge of her nose).
Front view of each pair (its own forward axis): pixels whose first hit is the old black frame lying ON the skin (a skin
face within JOIN mm of the hit point), near the old frame outline and at the frame's depth (brows and hair excluded).
Writes marks_<name>.npy (front-view mask) and marks_<name>.png (close-up: marks red, old frame outline blue).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(H))
import raycam  # noqa: E402

JOIN = 0.5
z = np.load(H / "src.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
sc = raycam.scene_of(V, F)
c = V[F].mean(1)
for name in sys.argv[1:] or ["dad", "mom"]:
    m = dict(np.load(H / f"masks2_{name}.npz"))
    mp = np.load(H / f"maps_{name}.npz")
    r, u, d, PX, HW, HHH = m["r"], m["u"], m["d"], float(m["px"]), float(m["hw"]), float(m["hh"])
    cen = mp["cen"]
    M = m["M"]
    Hh, W = M.shape
    gx, gy = np.meshgrid((np.arange(W) + 0.5) * PX - HW, HHH - (np.arange(Hh) + 0.5) * PX)
    org = cen[None] + gx.reshape(-1, 1) * r + gy.reshape(-1, 1) * u - d * 60
    res = sc.run(org.astype(np.float32), np.repeat(d[None], len(org), 0).astype(np.float32), output=1)
    hit = res["geomID"] >= 0
    prim = np.where(hit, res["primID"], -1).astype(np.int64)
    pt = org + d * res["tfar"][:, None]
    fmed = float(np.nanmedian(mp["front"][M]))
    t1r = (res["tfar"] - fmed).reshape(Hh, W)   # tfar is measured from 60 mm in front, like maps.front
    blk = (hit & (L[np.maximum(prim, 0)] == 1)).reshape(Hh, W)
    lo, hi = pt[hit].min(0) - 2, pt[hit].max(0) + 2
    sk = np.flatnonzero((L == 0) & np.all((c > lo) & (c < hi), 1))
    tree = cKDTree(c[sk])
    dist = np.full(Hh * W, np.inf)
    q = np.flatnonzero(blk.reshape(-1))
    dist[q], _ = tree.query(pt[q], distance_upper_bound=2.0)
    dist = dist.reshape(Hh, W)
    # the joints: black surface that flows SMOOTHLY (no depth jump) out of the old frame and is not the standing-off
    # frame itself.  Brows and hair are black too, but sit ~3 mm behind the rim: a depth jump separates them.
    near = ndimage.distance_transform_edt(~M) * PX <= 3.0
    cand = blk & ~M & near & (dist <= 2.0)
    S = M | cand
    ids = -np.ones((Hh, W), np.int64)
    ids[S] = np.arange(S.sum())
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    ei, ej = [], []
    for a, b in ((np.s_[:, :-1], np.s_[:, 1:]), (np.s_[:-1, :], np.s_[1:, :])):
        ok = S[a] & S[b] & (np.abs(t1r[a] - t1r[b]) < 0.2)
        ei.append(ids[a][ok]); ej.append(ids[b][ok])
    ei = np.concatenate(ei); ej = np.concatenate(ej)
    g = coo_matrix((np.ones(len(ei)), (ei, ej)), shape=(S.sum(), S.sum()))
    nc, labc = connected_components(g, directed=False)
    lab_img = -np.ones((Hh, W), np.int64)
    lab_img[S] = labc
    good = np.unique(lab_img[M])
    mark = cand & np.isin(lab_img, good) & (dist <= JOIN + 0.5)
    lab, nl = ndimage.label(mark)
    sz = ndimage.sum(mark, lab, range(1, nl + 1)) * PX * PX
    mark = np.isin(lab, 1 + np.flatnonzero(sz >= 0.05))
    np.save(H / f"marks_{name}.npy", mark)
    np.save(H / f"t1r_{name}.npy", t1r)
    ys, xs = np.nonzero(mark)
    print(f"{name}: joints {mark.sum() * PX * PX:.2f} mm2 in {len(np.unique(lab[mark]))} spots; "
          f"x {gx[0, xs].min():.1f}..{gx[0, xs].max():.1f}  y {gy[ys, 0].min():.1f}..{gy[ys, 0].max():.1f}")
    img, _, _ = raycam.render(V, F, L, ["#E6BAA8", "#0E0E10", "#F1ECE1", "#17254F"], d, cen, HW, HHH, PX, sc)
    edge = M & ~ndimage.binary_erosion(M, iterations=2)
    img[edge] = (40, 90, 255)
    img[mark] = (255, 0, 0)
    y0, y1 = max(0, ys.min() - 140), min(Hh, ys.max() + 140)
    x0, x1 = max(0, xs.min() - 200), min(W, xs.max() + 200)
    Image.fromarray(img[y0:y1, x0:x1]).resize(((x1 - x0) * 2, (y1 - y0) * 2)).save(H / f"marks_{name}.png")
