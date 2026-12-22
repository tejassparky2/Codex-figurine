"""h4_corner.py IN.npz FACES.npz OUT.npz DEBUG.jpg : r8i, both INNER eye corners: the lash start is extended along the lash clay to the corner
white point as ONE smooth outline cut into the triangles (never face by face).  Evidence = bare_edge --faces targets (`to` == black) inside the
corner windows only (her face frame): skin / white faces on lash clay.  New black = old black OR (closing 0.05 + gaussian 0.06 mm of
old black + target black, kept within 0.12 mm of the target), additions only: no black is removed, nothing outside the windows changes.
Env PPM (250).  Windows: her right inner corner u -3.0..-1.4, v -0.7..0.4; her left inner corner u 3.9..5.4, v -0.4..0.8."""
import sys, os, json
import numpy as np, cv2
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
sys.path.insert(0, "C:/Users/tejas/Documents/figurines/projects/couple_gown_sherwani/color_r8"); import hmap
sys.path.insert(0, str(fgrid.ROOT / "scripts")); from face_trace import cut_split  # noqa
WINS = {"R_inner": (-3.0, -1.4, -0.7, 0.4), "L_inner": (3.9, 5.4, -0.4, 0.8)}
PPM = int(os.environ.get("PPM", 250))
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); extra = {k: z[k] for k in z.files if k not in ("v", "f", "l")}
TO = np.load(sys.argv[2])["to"].astype(np.int64); assert len(TO) == len(F)
o, eu, ev, en = fgrid.frame(); rep = {}; dbg = []
for nm, (a0, a1, b0, b1) in WINS.items():
    C = V[F].mean(1); q = C - o; ac, bc, hc = q @ eu, q @ ev, q @ en
    keep = (ac > a0 - 1) & (ac < a1 + 1) & (bc > b0 - 1) & (bc < b1 + 1) & (np.abs(hc) < 6)
    g = fgrid.grid(V, F, keep, o, eu, ev, en, a0, a1, b0, b1, PPM); fid = g["fid"]; ok = fid >= 0
    lab = np.where(ok, L[np.clip(fid, 0, None)], -1); tgt = np.where(ok, TO[np.clip(fid, 0, None)], -1)
    B0 = lab == 1; TB = (tgt == 1) & np.isin(lab, (0, 2))
    r = lambda mm: max(1, int(round(mm * PPM))); disk = lambda mm: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r(mm) + 1,) * 2)
    U = cv2.morphologyEx((B0 | TB).astype(np.uint8), cv2.MORPH_CLOSE, disk(0.05)).astype(bool)
    S = ndi.gaussian_filter(U.astype(np.float32), 0.06 * PPM) > 0.5
    NEW = B0 | (S & ndi.binary_dilation(TB, structure=disk(0.12).astype(bool)) & np.isin(lab, (0, 2)))
    SD = hmap.sdf_of(NEW, PPM, 0.04 * PPM)
    hfill = np.where(np.isfinite(g["h"]), g["h"], -99.0)
    win = lambda P_: (((P_ - o) @ eu) > a0) & (((P_ - o) @ eu) < a1) & (((P_ - o) @ ev) > b0) & (((P_ - o) @ ev) < b1)
    hV = (V - o) @ en; hm = fgrid.sample(hfill, g, V, -99); vm = np.flatnonzero(win(V) & (hV > hm - 0.25))
    sv = np.full(len(V), np.nan); sv[vm] = fgrid.sample(SD.astype(np.float64), g, V[vm], 9.0)
    sv[vm[np.abs(sv[vm]) > 0.15]] = np.nan                       # cut only near the new outline
    fk = [k for k in extra if len(extra[k]) == len(F)]; arrs = [L, TO] + [extra[k] for k in fk]
    V, F, arrs, ncut = cut_split(V, F, sv, arrs, tmin=0.06); L, TO = arrs[0], arrs[1]
    for k, arr in zip(fk, arrs[2:]): extra[k] = arr
    C = V[F].mean(1); hc = (C - o) @ en; hmc = fgrid.sample(hfill, g, C, -99); sdc = fgrid.sample(SD.astype(np.float64), g, C, 9.0)
    A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    to_b = win(C) & (hc > hmc - 0.25) & (sdc < 0) & np.isin(L, (0, 2))
    rep[nm] = dict(cuts=int(ncut), skin_to_black_mm2=round(float(A[to_b & (L == 0)].sum()), 3), white_to_black_mm2=round(float(A[to_b & (L == 2)].sum()), 3),
                   target_px_mm2=round(float(TB.sum()) / PPM ** 2, 3), added_px_mm2=round(float((NEW & ~B0).sum()) / PPM ** 2, 3))
    L[to_b] = 1; print(nm, rep[nm])
    pal = np.array([[168, 186, 230], [32, 28, 28], [242, 244, 244]] + [[200, 200, 200]] * 6, np.uint8)
    im = pal[np.clip(lab, 0, 8)]; im[~ok] = 255; im2 = pal[np.where(NEW, 1, np.clip(lab, 0, 8))]; im2[~ok] = 255
    im3 = im.copy(); im3[TB] = (0, 0, 255)
    dbg.append(np.hstack([im, im3, im2]))
W_ = max(d.shape[1] for d in dbg); cv2.imwrite(sys.argv[4], np.vstack([np.pad(d, ((0, 4), (0, W_ - d.shape[1]), (0, 0)), constant_values=255) for d in dbg]))
out = {"v": V, "f": F.astype(np.int32), "l": L.astype(np.int16)}
for k in extra: out[k] = extra[k]
np.savez(sys.argv[3], **out); json.dump(rep, open(sys.argv[3] + ".json", "w"))
