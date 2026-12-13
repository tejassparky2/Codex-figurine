"""r1k3 diagnosis: relief maps (sculpt height above a smooth base) in the bride's face frame for the owner's circles,
with the current paint outlines on top.  cols: label | relief (H - gaussian 0.45 mm base) | crease.  Front camera."""
import sys; sys.path.insert(0, '.')
import numpy as np, cv2
from scipy import ndimage as ndi
import k_common as kc
from k_common import hc
hmap = hc.hmap
PAL = {0: (168, 186, 230), 1: (20, 20, 20), 2: (240, 240, 240), 3: (51, 204, 255), 4: (0, 200, 0), 5: (30, 30, 190)}


def proj(z, who, a0, b0, half, ppm, sel=None):
    o, eu, ev, en, _ = hc.frame(who)
    c = o + a0 * eu + b0 * ev
    return hmap.Proj(z["V"], z["f"].astype(np.int64), c, en, ev, half, ppm, sel)


def maps(z, pr, sig=0.45):
    ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0)
    Lim = np.where(ok, z["l"][fid], -1)
    Hf = np.where(ok, pr.H, np.nan)
    from k_common import hc as _h
    Hfill = hc.relief.fill_nan(Hf) if hasattr(hc, "relief") else Hf
    base = cv2.GaussianBlur(Hfill.astype(np.float32), (0, 0), sig * pr.ppm)
    rel = np.where(ok, Hfill - base, np.nan)
    cr = hmap.crease(Hfill, pr.ppm, 0.03)
    return Lim, rel, cr


def sheet(z, who, spots, out, ppm=80):
    rows = []
    for nm, (a0, b0, half) in spots.items():
        pr = proj(z, who, a0, b0, half, ppm)
        Lim, rel, cr = maps(z, pr)
        li = np.zeros(Lim.shape + (3,), np.uint8)
        for k, col in PAL.items(): li[Lim == k] = col
        r = hmap.vis(rel, -0.12, 0.12); e = hmap.vis(np.clip(np.nan_to_num(cr), 0, 20), 0, 8)
        for im in (li, r, e):
            for k in (1, 2, 3, 5):
                hmap.contour(im, Lim == k, (0, 0, 255) if k != 3 else (0, 160, 255))
        row = np.concatenate([li, r, e], 1)
        cv2.putText(row, nm, (5, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 200), 1)
        rows.append(row)
    Wd = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 0), (0, Wd - r.shape[1]), (0, 0)), constant_values=255) for r in rows]
    cv2.imwrite(str(out), np.concatenate(rows, 0))


SPOTS = {"1 R brow head+bindi": (-1.3, 2.1, 1.6), "2 R eye inner": (-2.6, 0.3, 1.0), "3 L brow tail": (5.3, 2.2, 1.6),
         "3b R brow tail": (-6.2, 1.9, 1.6), "4 nath": (2.0, -3.7, 2.0)}
if __name__ == "__main__":
    z = hc.load("bride", kc.WORK / (sys.argv[1] if len(sys.argv) > 1 else "bride_k.npz"))
    sheet(z, "bride", SPOTS, kc.WORK / (sys.argv[2] if len(sys.argv) > 2 else "k14_relief.jpg"))
