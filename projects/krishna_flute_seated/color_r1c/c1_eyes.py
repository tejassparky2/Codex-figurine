"""r1c c1 (copy of color_r1b/e2_eyes.py): LOWER LASH OFF (coordinator: it read as eyeliner, the art has a soft lower lid);
the lower-lash band of r1b is reset to skin (zone grows 0.9 mm below the opening); upper-lash wing beyond the OUTER tip
only at or above the tip row (r1b: the wing wrapped round the tip = the downward hook on eye_l).
r1b e2: semi-real eyes on the CLAY opening (RULES 4.10).  Per eye (head frame grid 80 px/mm, centre = r1 iris):
opening = e1 clay opening, opened 0.15 mm (drops the canthus tails along the lower-lid crease), largest piece;
OH = mean opening height at the iris of both eyes; OH < 1.8 -> iris r 0.58 OH + 0.4 mm upper lash (brief), else
0.8 OH + 0.22 mm; same r both eyes, r1 iris centres (gaze = head direction, mirror-symmetric).
upper lash = band <= LASH above the opening (inside the almond's columns); lower lash = the sculpted strand row under
the lower lid (roughness > TLL, 0.08-0.5 mm below the opening), closed into a band.
Cuts: white SDF and black SDF (conforming, tmin 0.06); zone = opening + lashes + 0.5 mm: white / black / skin.
in work/d1.npz -> work/e2.npz"""
import sys, json, os
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r
from scipy import ndimage as ndi
from PIL import Image
PPM = 80; TLL = float(os.environ.get("TLL", 0.03)); LOWER = os.environ.get("LOWER", "0") == "1"
s4 = json.load(open(r.R1 / "work/s4.json")); e1 = json.load(open(r.B1 / "e1.json"))
z, V, F, L = r.load(r.B1 / "krishna_r1b.npz")
OH = float(np.mean([e1[e]["oh_at_iris"] for e in e1]))
RI, LASH = (0.58 * OH, 0.40) if OH < 1.8 else (0.8 * OH, 0.22)
info = {"OH_mean": round(OH, 3), "iris_r": round(RI, 3), "lash": LASH}
dbg = []
for e in ("eye_l", "eye_r"):
    c = z["v"].astype(float)[z["f"].astype(np.int64)].mean(1); a, b, hh = r.abh(c)
    ia, ib = s4["eyes"][e]["iris_centre_ab"]
    keep = (np.abs(a - ia) < 6) & (np.abs(b - ib) < 6) & (hh > -6)
    V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    rr = r.RL.relief(V, F, (ia, ib), 3.6, PPM, rad=0.8, ball=4.0, keep=keep)
    g = rr["g"]; A, B = g["a"], g["b"]; ok = g["fid"] >= 0
    
    m = np.load(r.B1 / f"open_{e}.npy")
    m = ndi.binary_opening(m, structure=r.disk(0.25 * PPM)) & m      # r1b try 1 (0.15) kept the inner-canthus tail
    lb, k = ndi.label(m)
    if k > 1: m = lb == 1 + int(np.argmax(ndi.sum(m, lb, range(1, k + 1))))
    m = ndi.gaussian_filter(m.astype(float), 0.04 * PPM) > 0.5
    iris = m & (np.hypot(A - ia, B - ib) < RI)
    white = m & ~iris
    cols = m.any(0); top = np.where(cols, np.argmax(m, 0), -1); bot = np.where(cols, m.shape[0] - 1 - np.argmax(m[::-1], 0), -1)
    yy = np.arange(m.shape[0])[:, None]
    dist = ndi.distance_transform_edt(~m) / PPM
    above = cols[None, :] & (yy < top[None, :]); below = cols[None, :] & (yy > bot[None, :])
    outer = (A < A[m].min() + 0.05) if ia < 0 else (A > A[m].max() - 0.05)      # beyond the OUTER tip (away from the nose)
    tipc = np.argmin(np.where(m.any(0), A[0], np.inf)) if ia < 0 else np.argmax(np.where(m.any(0), A[0], -np.inf))
    tipr = float(np.mean(np.flatnonzero(m[:, tipc])))
    outer &= yy <= tipr + 0.02 * PPM                                            # r1c: no wrap below the tip (hook)
    up = (above | (outer & ~below)) & (dist <= LASH)
    up = ndi.gaussian_filter(up.astype(float), 0.04 * PPM) > 0.5
    lo = np.zeros_like(m)
    if LOWER:
        # lower lash = the sculpted bead row under the lower lid (bumps above a 0.12 mm grey opening): a band at the
        # row's median distance +- 0.13 mm, over the columns where the row exists (closed 0.4 mm along the lid)
        Hn = np.where(ok, rr["h"], np.nan)[tuple(ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True))]
        bump = Hn - ndi.grey_opening(Hn, footprint=r.disk(0.12 * PPM))
        bp = below & (dist > 0.15) & (dist < 0.75) & (bump > 0.02)
        if bp.sum() > 20:
            dm = float(np.median(dist[bp]))
            # one continuous row from the first to the last column the sculpted beads cover (try 2 closed only 0.4 mm:
            # the band broke into dashes)
            cbx = np.flatnonzero(bp.sum(0) >= 2); cb = np.zeros(bp.shape[1], bool)
            if len(cbx): cb[cbx.min():cbx.max() + 1] = True
            lo = below & cb[None, :] & (np.abs(dist - dm) < 0.13)
            lo = ndi.gaussian_filter(lo.astype(float), 0.05 * PPM) > 0.5
            info.setdefault("lower_row_dist", {})[e] = round(dm, 3)
    blk = iris | up | lo
    zone = (ndi.binary_dilation(m | up | lo, iterations=int(0.5 * PPM)) | (below & (dist < 0.9))) & ok   # r1c: + old lower lash
    S_W = r.sdf(white, PPM); S_B = r.sdf(blk, PPM)
    vis = r.vis_faces(V, F, g, ZT=0.2, ndot=-0.2)
    x, y = r.hmap.to_px(g, c); xi = np.clip(np.round(x).astype(int), 0, g["W"] - 1); yi = np.clip(np.round(y).astype(int), 0, g["W"] - 1)
    inb = (x >= 0) & (y >= 0) & (x < g["W"]) & (y < g["W"])
    inz = inb & zone[yi, xi] & vis & np.isin(L, [r.SKIN, r.BLACK, r.WHITE])
    vx = np.zeros(len(V), bool); vx[F[inz].ravel()] = True
    z, fmW, inz2, n1 = r.design_cut(z, S_W, g, inz, vx)
    V = z["v"].astype(float); F = z["f"].astype(np.int64)
    vx = np.zeros(len(V), bool); vx[F[inz2].ravel()] = True
    z, fmB, inz3, n2 = r.design_cut(z, S_B, g, inz2, vx)
    V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    # recompute both fields on the final faces (vertex samples)
    sw = np.full(len(V), np.nan); sb = np.full(len(V), np.nan); vx = np.zeros(len(V), bool); vx[F[inz3].ravel()] = True
    sw[vx] = r.hmap.sample(S_W, g, V[vx]); sb[vx] = r.hmap.sample(S_B, g, V[vx])
    fw = np.nanmean(sw[F], 1); fb = np.nanmean(sb[F], 1)
    Af = r.job.areas(V, F)
    newL = np.where(fw < 0, r.WHITE, np.where(fb < 0, r.BLACK, r.SKIN))
    ch = inz3 & np.isfinite(fw) & np.isfinite(fb)
    before = {k: round(float(Af[ch & (L == k)].sum()), 3) for k in (0, 1, 2)}
    L[ch] = newL[ch]
    z["l"] = L.astype(np.uint8)
    if "protect" in z:
        P = z["protect"].astype(bool); P[ch] = True; z["protect"] = P
    after = {k: round(float(Af[ch & (L == k)].sum()), 3) for k in (0, 1, 2)}
    info[e] = {"cuts": [n1, n2], "zone_before": before, "zone_after": after, "white_mm2_2d": round(float(white.sum()) / PPM ** 2, 3),
               "iris_mm2_2d": round(float(iris.sum()) / PPM ** 2, 3), "upper_lash_mm2": round(float(up.sum()) / PPM ** 2, 3),
               "lower_lash_mm2": round(float(lo.sum()) / PPM ** 2, 3), "width": round(float(A[m].max() - A[m].min()), 3)}
    img = np.full(m.shape + (3,), (230, 186, 168), np.uint8); img[white] = (244, 244, 244); img[blk] = (20, 20, 22)
    dbg.append(img)
Image.fromarray(np.concatenate(dbg, 1)).save(r.CK / "c1_design.png")
np.savez(r.WB / "c1.npz", **z)
json.dump(info, open(r.WB / "c1.json", "w"), indent=1); print(json.dumps(info))
