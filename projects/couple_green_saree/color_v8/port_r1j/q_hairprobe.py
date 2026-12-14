"""PORT q-round fault B probe (coordinator: "v8 clay has the sculpted hair strands down to about eye level at both
temples ... v8 paint stops above the brow"): per temple, a height map along a side view (bride frame normal turned
YAW deg about up), crease (r6 hmap.crease 0.04 mm), labels, strand texture = local fraction of crease > T_TEX px
(Gaussian TEX_SIG mm).  usage: q_hairprobe.py IN.npz OUT_prefix [yaw]  -> OUT_prefix_{l,r}.png"""
import sys, os
import numpy as np, cv2
from scipy import ndimage as ndi
import j_common as jc
from j_common import r6, hmap
P = 40; HALF = float(os.environ.get("QH_HALF", 6.0)); UC, VC = float(os.environ.get("QH_U", 7.2)), float(os.environ.get("QH_V", 1.5))
IN, OUT = sys.argv[1], sys.argv[2]; YAW = float(sys.argv[3]) if len(sys.argv) > 3 else 55.0
T_TEX, TEX_SIG = float(os.environ.get("T_TEX", 2.0)), float(os.environ.get("TEX_SIG", 0.30))
z = np.load(IN); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); per = z["person"]
o, R, U, N, _ = jc._frame("bride")
cen = V[F].mean(1); q = cen - o; u, v, n = q @ R, q @ U, q @ N
COL = {0: (168, 186, 230), 1: (30, 30, 30), 2: (250, 250, 250), 3: (51, 204, 255), 4: (60, 140, 40), 5: (40, 40, 200)}
for s, sg in (("l", -1), ("r", 1)):
    th = np.radians(YAW); nd = np.cos(th) * N + sg * np.sin(th) * R; nd /= np.linalg.norm(nd)
    # temple point: front-most bride face near (u=sg*7.2, v=1.5) along nd
    k = (per == 1) & (np.abs(u - sg * UC) < 0.8) & (np.abs(v - VC) < 0.8)
    at = cen[k][np.argmax(cen[k] @ nd)]
    sel = (per == 1) & (np.linalg.norm(cen - at, axis=1) < HALF * 2.2)
    pr = hmap.Proj(V, F, at, nd, U, HALF, P, sel)
    ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0)
    cr = np.clip(np.nan_to_num(hmap.crease(pr.H, P, 0.04)), 0, 10)
    tex = ndi.gaussian_filter((cr > T_TEX).astype(np.float32), TEX_SIG * P)
    Lim = np.where(ok, L[fid], -1)
    lab = np.zeros(Lim.shape + (3,), np.uint8)
    for kk, c in COL.items(): lab[Lim == kk] = c
    tv = (np.clip(tex / 0.4, 0, 1) * 255).astype(np.uint8)
    im = [hmap.vis(pr.H), hmap.vis(cr, 0, 6), lab, cv2.applyColorMap(tv, cv2.COLORMAP_JET)]
    # u/v grid of the bride frame (1 mm) on every tile
    yy, xx = np.mgrid[0:pr.W, 0:pr.W]
    Uim = np.where(ok, u[fid], np.nan); Vim = np.where(ok, v[fid], np.nan)
    for x in im:
        for g in np.arange(-12, 12.01, 2.0):
            gm = np.nan_to_num(Vim, nan=-99) >= g; edge = gm ^ ndi.binary_erosion(gm)
            x[edge & ok] = (0, 0, 255) if g % 4 == 0 else (0, 160, 255)
        hmap.contour(x, Lim == 1, (255, 0, 255))
    cv2.imwrite(f"{OUT}_{s}.png", np.concatenate([np.concatenate(im[:2], 1), np.concatenate(im[2:], 1)], 0))
    print(s, "at", np.round(at, 3), "u %.2f v %.2f" % ((at - o) @ R, (at - o) @ U))
