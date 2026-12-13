"""bride eyes: white on the sculpted lid (outside the l1 opening + TOL) -> whole-face relabel, NO cut (the r1m m3 cut
shattered the long corner triangles): upper lid -> black (lash down to the opening edge), lower lid -> skin.
A white face moves only when >= FR of its visible pixels lie outside the opening (+TOL).  usage: m13_lid.py IN OUT"""
import sys, os, json
import numpy as np
from scipy import ndimage as ndi
import m_common as mc
sys.path.insert(0, str(mc.JOBD / "color_r1k"))
import l1_clay as l1  # noqa
IN, OUT = sys.argv[1], sys.argv[2]; FR = float(os.environ.get("FR", 0.6))
z, m = mc.load_m("bride", IN); L = z["l"].copy()
eg = l1.eye_geo("bride"); Dsh = l1.shared_depth(z, m, "bride", L, eg)
_, ar = mc.r6.normals(z["V"], z["f"])
info = {}
for side in ("R", "L"):
    pr, d, inf = l1.eye_open(z, m, "bride", side, L, eg, D_force=Dsh)
    W = ndi.binary_dilation(d["open"], iterations=max(1, int(round(l1.TOL * l1.PPM))))
    ok = pr.ids >= 0; fid = np.where(ok, pr.ids, 0)
    # opening's top / bottom per column -> upper / lower lid
    cols = np.arange(W.shape[1]); top = np.full(W.shape[1], -1); bot = np.full(W.shape[1], -1)
    for x in cols[W.any(0)]:
        ys = np.flatnonzero(W[:, x]); top[x] = ys.min(); bot[x] = ys.max()
    wh = ok & (L[fid] == mc.WHITE)
    n_all = np.bincount(fid[wh], minlength=len(L)); n_out = np.bincount(fid[wh & ~W], minlength=len(L))
    yy, xx = np.nonzero(wh & ~W)
    mid = np.where(top[xx] >= 0, 0.5 * (top[xx] + bot[xx]), np.nan)
    # image rows grow downwards? check with the B coordinate (up)
    up_is_small_row = np.nanmean(d["B"][: W.shape[0] // 4]) > np.nanmean(d["B"][-W.shape[0] // 4:])
    upper_px = (yy < mid) if up_is_small_row else (yy > mid)
    upper_px |= np.isnan(mid) & False
    n_up = np.bincount(fid[yy, xx][upper_px], minlength=len(L))
    mv = (n_all > 0) & (n_out >= FR * n_all) & (L == mc.WHITE)
    to_blk = mv & (n_up >= 0.5 * n_out); to_skin = mv & ~to_blk
    L[to_blk] = mc.BLACK; L[to_skin] = mc.SKIN
    info[side] = dict(to_black_mm2=round(float(ar[to_blk].sum()), 3), to_skin_mm2=round(float(ar[to_skin].sum()), 3), faces=int(mv.sum()))
z2 = dict(z); z2["l"] = L
mc.save_m("bride", OUT, z2, m)
print(json.dumps(info)); json.dump(info, open(mc.CHK / f"m13_lid_{OUT}.json", "w"))
