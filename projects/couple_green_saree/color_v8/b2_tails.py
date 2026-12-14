"""color_v8 b2 (stage 2, FX3): her brow TAILS.  face_trace's brow arcs stop before the sculpted brow ridge does (the clay
tail runs on 1-2 mm past the paint, renders/s2_bride_brow{A,B}_before.jpg).  Per brow:
  height map along the brow normal (embree rays, PPM px/mm), relief = top-hat (disc TOPHAT mm), plateau = 60th pct on
  the old brow core; ridge = relief > FOOT x plateau, not eye / white / hair, within REACH mm of the old brow's OUTER end;
  tail path = geodesic (inside the ridge) from the old brow to the farthest ridge pixel (skimage MCP traceback),
  smoothed along its arc length (SIG mm); the designed tail = a stroke along that path starting at the old brow's medial
  axis (radius = its half width there) tapering linearly to RTIP at the tip (a constant-taper designed curve, no pixel
  outline); cut conformingly at its zero level (face_trace.cut_split, new vertices s = 0), inside -> black + protect.
Only ADDS paint (nothing turns to skin), only on this person's skin/black faces, never on the eye protect / white.
usage: b2_tails.py in.npz out.npz [who]   -> work/b2.json, renders/b2_<who>_<side>.png (relief + old/tail outlines)"""
import sys, json
from pathlib import Path
H0 = Path(__file__).resolve().parent
sys.path.insert(0, str(H0))
import numpy as np, v8
import cv2, trimesh
from scipy import ndimage as ndi
from scipy.ndimage import map_coordinates
from skimage.graph import MCP_Geometric
from face_trace import cut_split

PPM, TOPHAT, FOOT, REACH, SIG, RTIP, VIS = 50, 1.0, 0.30, 2.6, 0.15, 0.07, 0.50
z = dict(np.load(sys.argv[1])); OUT = sys.argv[2]
WHO = sys.argv[3:] or ["bride"]
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
akeys = [k for k in ("parent",) if k in z]
hd = v8.heads(); rep = {}


def fnorm(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); a = np.linalg.norm(n, axis=1)
    return n / np.maximum(a[:, None], 1e-12), a / 2


for who in WHO:
    pid = 0 if who == "groom" else 1
    h = hd[who]; o = np.asarray(h["origin"]); R = np.asarray(h["right"]); U = np.asarray(h["up"]); N = np.asarray(h["normal"])
    D = h["interocular_mm"]
    for side, sgn in (("L", -1), ("R", 1)):
        c = V[F].mean(1); rel = c - o; u, v, n = rel @ R, rel @ U, rel @ N
        box = (per == pid) & (sgn * u > 0.3) & (sgn * u < 0.85 * D) & (v > 0.2 * D) & (v < 0.6 * D) & (n > -0.4 * D)
        old = box & (L == v8.BLACK)
        if old.sum():
            old &= np.abs(u - np.median(u[old])) < 3.5
        nrm, ar = fnorm(V, F)
        cb = (c[old] * ar[old, None]).sum(0) / ar[old].sum()
        nb = (nrm[old] * ar[old, None]).sum(0); nb /= np.linalg.norm(nb)
        ea = R - nb * (R @ nb); ea /= np.linalg.norm(ea); eb = np.cross(nb, ea)
        if eb @ U < 0:
            eb = -eb
        HA, HB = 6.0, 3.4
        W_, H_ = int(2 * HA * PPM), int(2 * HB * PPM)
        A, B = np.meshgrid((np.arange(W_) + 0.5) / PPM - HA, HB - (np.arange(H_) + 0.5) / PPM)
        near = (np.linalg.norm(c - cb, axis=1) < 9) & (per == pid)
        sub = np.flatnonzero(near)
        tm = trimesh.Trimesh(V, F[sub], process=False)
        org = cb + A.ravel()[:, None] * ea + B.ravel()[:, None] * eb + nb * 6
        loc, ri, ti = tm.ray.intersects_location(org, np.tile(-nb, (len(org), 1)), multiple_hits=False)
        Hm = np.full(len(org), np.nan); Hm[ri] = (loc - cb) @ nb
        Fid = np.full(len(org), -1); Fid[ri] = sub[ti]
        Hm = Hm.reshape(H_, W_); Fid = Fid.reshape(H_, W_); ok = Fid >= 0; fc = np.maximum(Fid, 0)
        Lim = np.where(ok, L[fc], -1)
        oldm = ok & old[fc]
        lo_, no_ = ndi.label(oldm)                     # r2: the brow = the biggest black piece (temple hair is not it)
        if no_ > 1:
            oldm = lo_ == (1 + int(np.argmax(ndi.sum(oldm, lo_, range(1, no_ + 1)))))
        eyem = ok & ((prot[fc] & (v[fc] < 0.18 * D)) | (Lim == v8.WHITE))
        eyem = ndi.binary_dilation(eyem, iterations=int(0.15 * PPM))
        hairm = ok & (Lim == v8.BLACK) & ~oldm
        Hf = np.where(np.isfinite(Hm), Hm, np.nanmin(Hm))
        rr = int(TOPHAT * PPM); yy, xx = np.ogrid[-rr:rr + 1, -rr:rr + 1]
        base = ndi.gaussian_filter(ndi.grey_opening(Hf, footprint=(xx * xx + yy * yy) <= rr * rr), 0.15 * PPM)
        relf = np.where(ok, Hm - base, np.nan)
        core0 = ndi.binary_erosion(oldm, iterations=int(0.15 * PPM))
        pl = float(np.nanpercentile(relf[core0 if core0.sum() > 50 else oldm], 60))
        # the old brow's OUTER end (farthest from the midline along a): outer = sgn * a large
        aa_old = A[oldm] * sgn
        a_end = float(np.percentile(aa_old, 99.5))
        ridge = ok & (np.nan_to_num(relf, nan=-9) > FOOT * pl) & ~eyem & ~hairm
        dold = ndi.distance_transform_edt(~oldm) / PPM
        region = (A * sgn > a_end - 1.2) & (dold < REACH)
        ridge &= region
        lab_, nl = ndi.label(ridge | oldm)
        hit = np.unique(lab_[oldm]); hit = hit[hit > 0]
        ridge &= np.isin(lab_, hit)
        tail_zone = ridge & ~oldm & (A * sgn > a_end - 0.4)
        r_ = {"plateau_mm": round(pl, 3), "old_outer_end_a_mm": round(a_end, 2)}
        if tail_zone.sum() < 0.05 * PPM * PPM:
            r_["status"] = "no clay tail beyond the paint"; rep[f"{who}_{side}"] = r_; print(who, side, r_); continue
        # geodesic distance inside the ridge, from the old brow's outer third
        cost = np.where(ridge | oldm, 1.0, np.inf)
        starts = np.argwhere(oldm & (A * sgn > a_end - 0.8))
        mcp = MCP_Geometric(cost); dist, _ = mcp.find_costs([tuple(p) for p in starts])
        dz = np.where(tail_zone & np.isfinite(dist), dist, -1)
        tip = np.unravel_index(np.argmax(dz), dz.shape)
        print(who, side, "starts", len(starts), "tail px", int(tail_zone.sum()), "reachable", int((dz > 0).sum()), "tip", tip, dz[tip])
        if dz[tip] <= 0:
            r_["status"] = "tail not reachable inside the ridge"; rep[f"{who}_{side}"] = r_; print(who, side, r_); continue
        path = np.array(mcp.traceback(tip), float)             # skimage: from a start (old brow) to the tip
        geo_len = float(dz[tip]) / PPM
        if geo_len < 0.25:
            r_["status"] = f"tail shorter than 0.25 mm ({geo_len:.2f})"; rep[f"{who}_{side}"] = r_; print(who, side, r_); continue
        # start at the old brow medial axis nearest the path start, radius = half width there
        edt_old = ndi.distance_transform_edt(oldm)
        ii0, jj0 = np.mgrid[0:H_, 0:W_]
        p0 = path[0]   # r2: start on the old brow's medial axis = the widest point within 0.6 mm of where the path leaves it
        cand0 = np.argwhere(oldm & (np.hypot(ii0 - p0[0], jj0 - p0[1]) < 0.6 * PPM))
        k0 = cand0[np.argmax(edt_old[cand0[:, 0], cand0[:, 1]])]
        r0 = float(edt_old[tuple(k0)]) / PPM
        pts = np.vstack([k0[None].astype(float), path])
        # resample + smooth along the arc length
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        t = np.linspace(0, seg[-1], max(8, int(seg[-1] / (0.02 * PPM)) + 1))
        P = np.stack([np.interp(t, seg, pts[:, i]) for i in range(2)], 1)
        sg = SIG * PPM / max(t[1] - t[0], 1e-6)
        Ps = np.stack([ndi.gaussian_filter1d(P[:, i], sg, mode="nearest") for i in range(2)], 1)
        Ps[0], Ps[-1] = P[0], P[-1]
        rad = (r0 + (RTIP - r0) * t / t[-1]) * PPM
        # stroke SDF (mm): min over the path samples of |x - p| - r(p)
        ii, jj = np.mgrid[0:H_, 0:W_]
        bb_ = (ii >= Ps[:, 0].min() - 3 * r0 * PPM - 5) & (ii <= Ps[:, 0].max() + 3 * r0 * PPM + 5) & \
              (jj >= Ps[:, 1].min() - 3 * r0 * PPM - 5) & (jj <= Ps[:, 1].max() + 3 * r0 * PPM + 5)
        sdf = np.full((H_, W_), 9.0)
        qi, qj = ii[bb_].astype(float), jj[bb_].astype(float)
        best = np.full(len(qi), 1e9)
        for k in range(0, len(Ps), 2):
            best = np.minimum(best, np.hypot(qi - Ps[k, 0], qj - Ps[k, 1]) - rad[k])
        sdf[bb_] = best / PPM
        stroke = sdf < 0
        vs = np.unique(F[near]); q = V[vs] - cb
        qa, qb, qh = q @ ea, q @ eb, q @ nb
        pi_, pj_ = (HB - qb) * PPM - 0.5, (qa + HA) * PPM - 0.5
        inside = (pi_ >= 0) & (pi_ < H_ - 1) & (pj_ >= 0) & (pj_ < W_ - 1)
        hv = np.full(len(vs), np.nan); hv[inside] = Hm[np.round(pi_[inside]).astype(int), np.round(pj_[inside]).astype(int)]
        vis = inside & (np.abs(qh - hv) < VIS)
        sv = map_coordinates(sdf, [pi_, pj_], order=1, mode="nearest")
        vis &= sv < 0.6           # cut only round the stroke
        s = np.full(len(V), np.nan); s[vs[vis]] = sv[vis]
        V, F, outa, ncut = cut_split(V, F, s, [L, per, prot] + [z[k].astype(np.int64) for k in akeys])
        L, per, prot = outa[0], outa[1].astype(np.int64), outa[2].astype(bool)
        for k, arr in zip(akeys, outa[3:]):
            z[k] = arr
        s = np.concatenate([s, np.zeros(len(V) - len(s))])
        sf = np.where(np.isfinite(s[F]).all(1), s[F].mean(1), np.nan)
        c = V[F].mean(1); rel = c - o; u, v, n = rel @ R, rel @ U, rel @ N
        nrm, ar = fnorm(V, F)
        newb = (per == pid) & (sf < 0) & np.isin(L, [v8.SKIN, v8.BLACK]) & ~(prot & (v < 0.18 * D)) & (v > 0.12 * D)
        add = newb & (L == v8.SKIN)
        L[newb] = v8.BLACK; prot[newb] = True
        r_.update({"tail_geodesic_mm": round(geo_len, 2), "r0_mm": round(r0, 3), "rtip_mm": RTIP,
                   "tail_added_mm2": round(float(ar[add].sum()), 3), "tail_faces_added": int(add.sum()), "cut_faces": int(ncut),
                   "ridge_tail_2d_mm2": round(float(tail_zone.sum()) / PPM ** 2, 3),
                   "stroke_beyond_old_2d_mm2": round(float((stroke & ~oldm).sum()) / PPM ** 2, 3)})
        rep[f"{who}_{side}"] = r_; print(who, side, r_)
        x = np.nan_to_num(relf, nan=np.nanmin(relf)); x = ((x - x.min()) / max(x.max() - x.min(), 1e-9) * 255).astype(np.uint8)
        im = cv2.cvtColor(x, cv2.COLOR_GRAY2BGR)
        for mk_, col in ((oldm, (0, 0, 255)), (tail_zone, (0, 200, 0)), (stroke, (255, 255, 0))):
            cn2, _ = cv2.findContours(mk_.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            cv2.drawContours(im, cn2, -1, col, 1)
        cv2.imwrite(str(H0 / f"renders/b2_{who}_{side}.png"), im)
z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), person=per.astype(np.int8), protect=prot)
np.savez(OUT, **z)
json.dump(rep, open(H0 / "work/b2.json", "w"), indent=1)
