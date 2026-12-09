"""r1i step 0: the brow SEEDS (the brow width comes from here; BRIEF.md "Seeds").
  bride: the r1g brows as they are (color_r1g/work/final/bride.npz) -> work/bride_i1.npz (a copy) + centres.
  groom: color_r1e/work/final/groom.npz. Pad outline = the r1h trace (s_brows2.trace via h1_brows, as in r1h). Seed = a
         designed band along the UPPER edge of the pad: 0.70 mm wide in the middle, tapered to 0.52 (inner end) /
         0.42 mm (tail) over 22 % of the length at each end, inner end trimmed 0.35 mm, tail 0.15 mm; >= 0.30 mm image
         gap above the glasses frame, but never thinner than 0.42 mm (where the gap cannot be kept: length reported).
         Old brow paint outside the band -> skin. Frame, eyes (+0.4 mm), hair never change.
usage: i1_seed.py   (writes work/<who>_i1.npz, work/<who>_i1_eye.npy, work/<who>_i1_frame.npy, work/seed.json,
       work/band_groom_<side>.jpg)"""
import json
import numpy as np, cv2
from scipy import ndimage as ndi
import r1i_lib as RL
from r1i_lib import hc, r6
import h1_brows as h1
from h_common import hmap
import s_brows2 as SB

PPM = SB.PPM
W_MID, W_IN, W_TAIL, TAPER, TRIM_IN, TRIM_TAIL, GAP, W_MIN = 0.70, 0.52, 0.42, 0.22, 0.35, 0.15, 0.30, 0.42
TRIM_IN_SIDE = {"R": 0.35, "L": 0.65}   # try 2: the L inner end met a glasses-frame nub (0.16 mm touching): 0.30 mm shorter


def smoothstep(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def groom_band(z, m, side, c, old, rb, half, out):
    V, F, L = z["V"], z["f"], z["l"]
    cen = V[F].mean(1); N, ar = r6.normals(V, F)
    frame = m["frame"]
    sel = r6.ball(V, F, c, half * 2.2, cen)
    fixed = r6.design_fixed(V, F, m["eye"], 0.4, cen) | frame
    near = old & (L == r6.BLACK) & ~fixed
    n = (N[near] * ar[near, None]).sum(0); n /= np.linalg.norm(n)
    pr = hmap.Proj(V, F, c, n, [0, 0, 1], half, PPM, sel & ~frame)
    ids = pr.ids; ok = ids >= 0; fid = np.maximum(ids, 0)
    Lim = np.where(ok, L[fid], -1)
    near_img = ok & near[fid]; prot_img = ok & fixed[fid]
    B, base, hair, pl, info = SB.trace(pr, Lim, near_img, prot_img, str(RL.WORK / f"trace_groom_{side}.jpg"))
    # principal axis of the pad; perp sign -> image up (row decreases)
    ys, xs = np.nonzero(B); P = np.c_[xs, ys].astype(float); mu = P.mean(0)
    U = np.linalg.svd(P - mu, full_matrices=False)[2]
    if U[1][1] > 0:
        U[1] = -U[1]
    yy, xx = np.mgrid[0:pr.W, 0:pr.W]
    Q = np.stack([xx, yy], -1).astype(float) - mu
    T, PP = Q @ U[0], Q @ U[1]
    tb, pb = T[B], PP[B]
    t0, t1 = tb.min(), tb.max()
    # inner end = the end nearer the face midline
    pts = pr.P[ys, xs]; okp = np.isfinite(pts).all(1)
    a_, _, _ = hc.abh("groom", np.where(okp[:, None], pts, 0))
    lo = tb < np.percentile(tb, 3); hi = tb > np.percentile(tb, 97)
    inner_lo = np.abs(a_[okp & lo]).mean() < np.abs(a_[okp & hi]).mean()
    # upper edge per 1 px bin, smoothed (sigma 0.25 mm)
    nb = int(np.ceil(t1 - t0)) + 1
    bi = np.clip((tb - t0).astype(int), 0, nb - 1)
    up = np.full(nb, -np.inf); np.maximum.at(up, bi, pb)
    good = np.isfinite(up)
    up = np.interp(np.arange(nb), np.flatnonzero(good), up[good])
    up = ndi.gaussian_filter1d(up, 0.25 * PPM, mode="nearest")
    # trimmed range and s (0 = inner end, 1 = tail)
    tin = TRIM_IN_SIDE.get(side, TRIM_IN) if getattr(groom_band, "per_side", False) else TRIM_IN
    if inner_lo:
        ta, tb_ = t0 + tin * PPM, t1 - TRIM_TAIL * PPM
    else:
        ta, tb_ = t0 + TRIM_TAIL * PPM, t1 - tin * PPM
    s = (T - ta) / (tb_ - ta)
    s = s if inner_lo else 1 - s
    w = np.where(s < 0.5, W_IN + (W_MID - W_IN) * smoothstep(s / TAPER), W_TAIL + (W_MID - W_TAIL) * smoothstep((1 - s) / TAPER))
    UP = np.interp(T - t0, np.arange(nb), up)
    band = (T >= ta) & (T <= tb_) & (PP <= UP) & (PP >= UP - w * PPM) & ok
    # frame gap (image plane), as r1h measured it
    fi = np.flatnonzero(frame & sel)
    px, py, zz = pr.pix(cen[fi]); inb = (px >= 0) & (py >= 0) & (px < pr.W) & (py < pr.W)
    Fm = np.zeros(B.shape, bool); Fm[np.clip(py[inb].astype(int), 0, pr.W - 1), np.clip(px[inb].astype(int), 0, pr.W - 1)] = True
    Fm = ndi.binary_closing(ndi.binary_dilation(Fm, iterations=2), iterations=3)
    dF = ndi.distance_transform_edt(~Fm) / PPM
    top = (PP >= UP - W_MIN * PPM)
    band2 = band & ((dF >= GAP) | top)
    # per column: where the 0.30 mm gap could not be kept
    tcol = np.round(T[band2] - t0).astype(int)
    short = np.zeros(nb, bool)
    lowgap = band2 & (dF < GAP)
    if lowgap.any():
        short[np.unique(np.round(T[lowgap] - t0).astype(int).clip(0, nb - 1))] = True
    width_prof = []
    sb = s[band2]
    for k in range(10):
        msk = (sb >= k / 10) & (sb < (k + 1) / 10)
        width_prof.append(round(float(msk.sum() / max(len(np.unique(tcol[msk])), 1) / PPM), 3) if msk.any() else 0.0)
    gaps = dF[band2 & ~ndi.binary_erosion(band2)]
    # paint faces: visible face centroids inside band2 -> black; old paint outside -> skin
    Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 3)
    cand = np.flatnonzero(sel & ~fixed & ~z["cap"].astype(bool) & ((L == r6.SKIN) | old))
    px, py, zz = pr.pix(cen[cand])
    inb = (px > 0) & (py > 0) & (px < pr.W - 1) & (py < pr.W - 1)
    pxi, pyi = np.clip(np.round(px).astype(int), 0, pr.W - 1), np.clip(np.round(py).astype(int), 0, pr.W - 1)
    vis = inb & (zz - Dmin[pyi, pxi] < 0.25)
    inband = vis & band2[pyi, pxi]
    L = L.copy()
    newb = cand[inband]; L[newb] = r6.BLACK
    back = np.flatnonzero(old & (L == r6.BLACK)); back = np.setdiff1d(back, newb); L[back] = r6.SKIN
    # debug image: height + pad (blue) + band (red) + frame (green)
    vis_img = hmap.contour(hmap.contour(hmap.contour(hmap.vis(pr.H), B, (255, 120, 0)), band2, (0, 0, 255)), Fm, (0, 200, 0))
    cv2.imwrite(str(RL.WORK / f"band_groom_{side}.jpg"), vis_img)
    st = dict(pad_length_mm=round((t1 - t0) / PPM, 2), band_length_mm=round((tb_ - ta) / PPM, 2),
              band_area_img_mm2=round(float(band2.sum()) / PPM ** 2, 3),
              band_width_profile_inner_to_tail_mm=width_prof,
              upper_edge_peak_pos=round(float((np.argmax(up[int(ta - t0):int(tb_ - t0)]) / max(tb_ - ta, 1)) if inner_lo
                                              else 1 - np.argmax(up[int(ta - t0):int(tb_ - t0)]) / max(tb_ - ta, 1)), 2),
              gap_to_frame_image_mm=dict(min=round(float(gaps.min()), 3), p10=round(float(np.percentile(gaps, 10)), 3),
                                         median=round(float(np.median(gaps)), 3)),
              length_gap_below_0p30_mm=round(float(short.sum()) / PPM, 2),
              faces_black=int(len(newb)), faces_back_to_skin=int(len(back)),
              black_mm2=round(float(ar[newb].sum()), 3), back_to_skin_mm2=round(float(ar[back].sum()), 3), trace=info)
    z = dict(z); z["l"] = L
    groom_band.last = dict(pr=pr, band=band2, fixed=fixed, sel=sel, old=old)     # for i5_groom_cut.py
    return z, st


if __name__ == "__main__":
    RL.WORK.mkdir(exist_ok=True)
    out = {}
    for who in ("groom", "bride"):
        z = hc.load(who); m = hc.masks(who, z)
        cs = h1.centres(who, z, m)
        if who == "groom":
            rb, half = h1.SIZES[who]
            for side in ("R", "L"):
                cc = h1.centres(who, z, m)[side]
                z, st = groom_band(z, m, side, cs[side]["c"], cc["old"], rb, half, out)
                out[f"groom_{side}"] = st
                print(side, json.dumps({k: v for k, v in st.items() if k != "trace"}))
        cs2 = h1.centres(who, z, m)
        out[f"{who}_targets"] = {k: np.round(v["c"], 4).tolist() for k, v in cs2.items()}
        out[f"{who}_seed_mm2"] = {k: round(v["old_area_box"], 3) for k, v in cs2.items()}
        hc.save(RL.WORK / f"{who}_i1.npz", z, who)
        np.save(RL.WORK / f"{who}_i1_eye.npy", m["eye"]); np.save(RL.WORK / f"{who}_i1_frame.npy", m["frame"])
        print(who, out[f"{who}_targets"], out[f"{who}_seed_mm2"])
    json.dump(out, open(RL.WORK / "seed.json", "w"), indent=1)
