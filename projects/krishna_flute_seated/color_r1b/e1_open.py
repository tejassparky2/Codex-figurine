"""r1b e1 (T0, RULES 4.10 'trace openings on the grey sculpt'): clay eye opening per eye = the low-relief eyeball
region (relief < TREL, opening r 0.8 mm ball 4) connected to the iris area, inside the lids; filled, closed 0.08,
opened 0.08 -> work/open_<e>.npy + check/e1_open.png (shaded clay with the opening outline in red, r1 in blue)"""
import sys, json, os
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r
from scipy import ndimage as ndi
from PIL import Image
TREL = float(os.environ.get("TREL", 0.06)); PPM = 80
s4 = json.load(open(r.R1 / "work/s4.json"))
z, V, F, L = r.load(r.WB / "d1.npz")
rows = []; info = {}
for e in ("eye_l", "eye_r"):
    d = dict(np.load(r.WB / f"eye_{e}.npz")); ok = d["fid"] >= 0; A, B = d["a"], d["b"]
    rel = np.nan_to_num(d["rel"], nan=9); H = d["H"]
    ia, ib = s4["eyes"][e]["iris_centre_ab"]
    box = ok & (np.abs(A - ia) < 3.6) & (np.abs(B - ib) < 1.8)
    low = box & (rel < TREL)
    lb, k = ndi.label(low)
    seeds = [(ia + da, ib + db) for da in (-1.6, -1.0, -0.5, 0, 0.5, 1.0, 1.6) for db in (-0.2, 0.0, 0.2)]
    hit = set()
    for sa, sb in seeds:
        q = np.nanargmin(np.where(box, (A - sa) ** 2 + (B - sb) ** 2, np.nan)); y, x = np.unravel_index(q, A.shape)
        if lb[y, x]: hit.add(lb[y, x])
    m = np.isin(lb, list(hit))
    m = ndi.binary_closing(np.pad(m, 20), structure=r.disk(0.1 * PPM))[20:-20, 20:-20]
    m = ndi.binary_fill_holes(m); m = ndi.binary_opening(m, structure=r.disk(0.08 * PPM))
    lb2, k2 = ndi.label(m)
    if k2 > 1: m = lb2 == 1 + int(np.argmax(ndi.sum(m, lb2, range(1, k2 + 1))))
    np.save(r.WB / f"open_{e}.npy", m)
    col = np.abs(A - ia) < 0.03
    bb = B[m & col]
    oh = float(bb.max() - bb.min()) if bb.size else 0
    aa = A[m]
    info[e] = {"open_mm2": round(float(m.sum()) / PPM ** 2, 2), "width": round(float(aa.max() - aa.min()), 3), "oh_at_iris": round(oh, 3),
               "top_bot_at_iris": [round(float(bb.max()), 3), round(float(bb.min()), 3)] if bb.size else None}
    idx = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True)
    Hn = np.where(ok, H, np.nan)[tuple(idx)]; gy, gx = np.gradient(Hn)
    sh = (np.clip(0.5 + (gx - gy) * PPM * 0.15, 0, 1) * 255).astype(np.uint8); img = np.stack([sh] * 3, -1)
    ed = m ^ ndi.binary_erosion(m, iterations=2); img[ed] = (255, 0, 0)
    Lim = np.where(ok, L[np.maximum(d["fid"], 0)], -1); wh = (Lim == 2) | ((Lim == 1) & ndi.binary_fill_holes(Lim == 2))
    ew = wh ^ ndi.binary_erosion(wh, iterations=2); img[ew] = (0, 90, 255)
    rows.append(img)
Image.fromarray(np.concatenate(rows, 1)).resize((1152, 288)).save(r.CK / "e1_open.png")
json.dump(info, open(r.WB / "e1.json", "w"), indent=1); print(info)
