"""r1h: brows of both people traced on the sculpt plateau and cut, with couple_gown_sherwani color_r6/s_brows2.py AS IS
(trace = s_brows2.trace, cut = relief.paint_h with the s_brows2 constants: PPM 50, T0_FRAC 0.12, M_OUT 0.03, M_IN 0.25,
ring 0.5, deep 0.8, specks < 0.3 mm2).  Changed for these meshes only:
  - brow centres: the area-weighted centroid of each brow's old paint (black in the brow box of the face frame, not the
    glasses frame, not the designed eye), seed ball / half view = s_brows2 sizes (bride 4.0 / 6.0, groom 4.5 / 6.5);
  - the groom's glasses frame is hidden from the height map (the brow pad is measured under it) and is fixed
    (never changes, no grow); the eyes are fixed with the s_brows2 0.4 mm grow;
  - meshes in the working frame (r1d.load); protect carried as bits (1 eye, 2 frame) through the cuts.
MEASURE (per brow, written to brow_measure.json): plateau (traced outline) length / max width / mean width / area,
height above the thin-plate base (plateau = 60th pct of the core as s_brows2, max = 97th pct), peak position along the
length from the inner end, gap to the glasses frame (groom: image gap under the brow + 3D min distance), old paint
area / max width / mean width.
usage: h1_brows.py [who ...]   (writes work/<who>_h1.npz, work/brow2_<name>.jpg, work/<who>_h1_prot.npy)"""
import sys, json, time
import numpy as np, cv2
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import h_common as hc
from h_common import r6, hmap, relief
import s_brows2 as SB

PPM = SB.PPM
SIZES = {"bride": (4.0, 6.0), "groom": (4.5, 6.5)}
BOX = dict(a0=1.0, a1=9.0, b0=0.6, b1=5.0)      # brow box in the face frame (mm): |a|, b


def centres(who, z, m):
    V, F, L = z["V"], z["f"], z["l"]
    C = V[F].mean(1); a, b, h = hc.abh(who, C); A = r6.normals(V, F)[1]
    out = {}
    for side, sg in (("R", -1), ("L", 1)):     # person's right = -a (screen left), left = +a
        k = ((L == hc.BLACK) & ~m["frame"] & ~m["eye"] & (sg * a > BOX["a0"]) & (sg * a < BOX["a1"]) & (b > BOX["b0"])
             & (b < BOX["b1"]) & (h > -3.0))
        # keep the piece nearest the eye line (hair is higher): lowest-b 90 % of the area by b
        kb = np.flatnonzero(k)
        if not len(kb):
            continue
        comp, n = r6.components(F, k)
        ar = np.bincount(comp[kb], A[kb], n); bm = np.bincount(comp[kb], b[kb] * A[kb], n) / np.maximum(ar, 1e-12)
        good = (ar > 0.3) & (bm < 3.5)
        sel = kb[good[comp[kb]]]
        c = (C[sel] * A[sel, None]).sum(0) / A[sel].sum()
        mk = np.zeros(len(F), bool); mk[sel] = True
        out[side] = dict(c=c, old=mk, old_area_box=float(A[sel].sum()),
                         a=[float(a[sel].min()), float(a[sel].max())], b=[float(b[sel].min()), float(b[sel].max())])
    return out


def shape_stats(B, pr, who, rel=None):
    """length along the principal axis, widths, inner end, peak position (mm, from the image mask B)."""
    ys, xs = np.nonzero(B)
    if len(xs) < 10:
        return {}
    P = np.c_[xs, ys].astype(float); mu = P.mean(0); U = np.linalg.svd(P - mu, full_matrices=False)[2]
    t = (P - mu) @ U[0]
    ln = (t.max() - t.min()) / PPM
    edt = ndi.distance_transform_edt(B)
    area = B.sum() / PPM ** 2
    # inner end = the end nearer the face midline (|a| smaller) -- face-frame a of the hit points
    pts = pr.P[ys, xs]; ok = np.isfinite(pts).all(1)
    a, _, _ = hc.abh(who, np.where(ok[:, None], pts, 0))
    lo_end, hi_end = t < np.percentile(t, 3), t > np.percentile(t, 97)
    sign = 1.0 if np.abs(a[ok & lo_end]).mean() < np.abs(a[ok & hi_end]).mean() else -1.0
    s = (t - t.min()) / max(t.max() - t.min(), 1e-9)
    s = s if sign > 0 else 1 - s
    # width profile along the length (perpendicular extent per 0.25 mm bin)
    nb = max(4, int(ln / 0.25)); bins = np.minimum((s * nb).astype(int), nb - 1)
    perp = (P - mu) @ U[1]
    wprof = [float((perp[bins == i].max() - perp[bins == i].min()) / PPM) if (bins == i).sum() > 3 else 0.0 for i in range(nb)]
    out = dict(length_mm=round(ln, 2), area_mm2=round(float(area), 3), max_width_mm=round(float(max(wprof)), 3),
               max_inscribed_width_mm=round(2 * float(edt.max()) / PPM, 3), mean_width_mm=round(float(area / ln), 3),
               width_profile_inner_to_tail_mm=[round(w, 2) for w in wprof],
               a_range=[round(float(a[ok].min()), 2), round(float(a[ok].max()), 2)])
    if rel is not None:
        r = np.nan_to_num(ndi.gaussian_filter(np.nan_to_num(rel), 0.1 * PPM)[ys, xs], nan=-9)
        k = int(np.argmax(r))
        out.update(peak_height_mm=round(float(np.nanpercentile(rel[B], 97)), 3), peak_pos_from_inner=round(float(s[k]), 2),
                   mean_height_mm=round(float(np.nanmean(rel[B])), 3))
    return out


def run(z, m, who, name, c, rb, half, oldbrow, log=print):
    V, F, L = z["V"], z["f"], z["l"]
    d = dict(v=V, f=F, l=L, cap=z["cap"].astype(bool), src=z["src"],
             protect=(m["eye"].astype(np.int8) | (2 * m["frame"].astype(np.int8))))
    cen = V[F].mean(1); N, ar = r6.normals(V, F)
    frame = (d["protect"] & 2) > 0
    sel = r6.ball(V, F, c, half * 2.2, cen)
    fixed = r6.design_fixed(V, F, (d["protect"] & 1) > 0, 0.4, cen) | frame
    # seed = this brow's old paint (its black component in the brow box), not a ball: a 4-4.5 mm ball caught the hair
    # lock tips (groom R: the trace went to a lock, 31.5 mm2 of hair would have turned skin) and the temple hair (bride)
    near = oldbrow & (L == r6.BLACK) & ~fixed
    n = (N[near] * ar[near, None]).sum(0); n /= np.linalg.norm(n)
    pr = hmap.Proj(V, F, c, n, [0, 0, 1], half, PPM, sel & ~frame)      # glasses hidden: the pad is measured under them
    ids = pr.ids; ok = ids >= 0; fid = np.maximum(ids, 0)
    Lim = np.where(ok, L[fid], -1)
    near_img = ok & near[fid]; prot_img = ok & fixed[fid]
    dbg = str(hc.WORK / f"brow2_{name}.jpg")
    B, base, hair, pl, info = SB.trace(pr, Lim, near_img, prot_img, dbg)
    rel = pr.H - base
    seed0 = (Lim == r6.BLACK) & near_img & ~prot_img
    meas = {"trace": info, "plateau": shape_stats(B, pr, who, rel), "old_paint": shape_stats(seed0, pr, who, rel)}
    # frame in the image (groom): frame face centroids projected; gap = image distance from the traced outline
    if frame.any():
        fi = np.flatnonzero(frame & sel)
        px, py, zz = pr.pix(cen[fi]); inb = (px >= 0) & (py >= 0) & (px < pr.W) & (py < pr.W)
        Fm = np.zeros(B.shape, bool); Fm[np.clip(py[inb].astype(int), 0, pr.W - 1), np.clip(px[inb].astype(int), 0, pr.W - 1)] = True
        Fm = ndi.binary_closing(ndi.binary_dilation(Fm, iterations=2), iterations=3)
        dF = ndi.distance_transform_edt(~Fm) / PPM
        # per column along the brow: gap from the brow's lower edge to the frame (image plane)
        gaps = dF[B & ~ndi.binary_erosion(B)]
        meas["frame_gap_image_mm"] = dict(min=round(float(gaps.min()), 3), p10=round(float(np.percentile(gaps, 10)), 3),
                                          median=round(float(np.median(gaps)), 3))
        meas["plateau_overlaps_frame_px_mm2"] = round(float((B & Fm).sum()) / PPM ** 2, 3)
        meas["old_paint_touches_frame_mm2"] = round(float((ndi.binary_dilation(seed0, iterations=2) & Fm).sum()) / PPM ** 2, 3)
        cv2.imwrite(str(hc.WORK / f"frame_{name}.jpg"), np.concatenate([hmap.contour(hmap.contour(hmap.vis(pr.H), Fm, (0, 200, 0)), B, (0, 0, 255)),
                                                                        hmap.contour(hmap.contour(hmap.vis(rel, -0.1, max(pl, 0.3) * 1.3), Fm, (0, 200, 0)), seed0, (255, 120, 0))], 1))
    # ---- the s_brows2 cut, as is ----
    zone = ndi.binary_dilation(B | near_img, iterations=int(0.6 * PPM)) & ~ndi.binary_dilation(hair, iterations=2)
    Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 5)
    bf = np.flatnonzero(sel & (L == r6.BLACK) & ~fixed)
    px, py, zz = pr.pix(cen[bf]); inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
    bf, px, py, zz = bf[inb], px[inb], py[inb], zz[inb]
    zn = ndi.map_coordinates(zone.astype(np.float32), [py, px], order=0) > 0.5
    relf = (cen[bf] - pr.c) @ pr.n - ndi.map_coordinates(relief.fill_nan(base), [py, px], order=1)
    dz = zz - ndi.map_coordinates(Dmin, [py, px], order=0)
    old = np.zeros(len(F), bool); old[bf[zn & (relf < pl + 0.4) & (dz < 0.8)]] = True
    old &= oldbrow                      # guard: only this brow's old paint may go back to skin (never hair)
    may = sel & ~fixed & ~d["cap"] & ((L == r6.SKIN) | old)
    t0 = max(0.05, SB.T0_FRAC * pl)
    d, added = relief.paint_h(d, pr, B, base, r6.BLACK, r6.SKIN, may, PPM, t0=t0, m_out=SB.M_OUT, m_in=SB.M_IN,
                              ring_mm=0.5, deep=0.8, out_faces=old, log=log)
    V, F, L = d["v"], d["f"], d["l"]
    reg = r6.ball(V, F, c, rb + 1.0) & np.isin(L, [r6.SKIN, r6.BLACK])
    fixed2 = r6.design_fixed(V, F, (d["protect"] & 1) > 0, 0.4) | ((d["protect"] & 2) > 0)
    L2 = r6.clean_specks(V, F, L, reg, [r6.SKIN, r6.BLACK], 0.3, keep=fixed2, log=log)
    info.update(t0=round(t0, 3), faces_added=added, speck_faces=int((L2 != L).sum()),
                old_brow_mm2=round(float(ar[old].sum()), 2))
    z = dict(z); z.update(V=V, f=F, l=L2, cap=d["cap"], src=d["src"])
    m = {"eye": (d["protect"] & 1) > 0, "frame": (d["protect"] & 2) > 0}
    # painted brow after the cut: black faces in the zone (3D) -> gap to the frame in 3D
    if m["frame"].any():
        C2 = V[F].mean(1); inzone = r6.ball(V, F, c, rb + 1.0, C2) & (L2 == r6.BLACK) & ~m["frame"] & ~fixed2
        fz = r6.ball(V, F, c, rb + 3.0, C2) & m["frame"]
        if inzone.any() and fz.any():
            dd, _ = cKDTree(C2[fz]).query(C2[inzone])
            meas["brow_black_to_frame_3d_mm"] = dict(min=round(float(dd.min()), 3), p5=round(float(np.percentile(dd, 5)), 3))
    log(f"  {name}: {json.dumps(info)}")
    return z, m, info, meas


if __name__ == "__main__":
    whos = sys.argv[1:] or ["groom", "bride"]
    allm = json.load(open(hc.WORK / "brow_measure_raw.json")) if (hc.WORK / "brow_measure_raw.json").exists() else {}
    for who in whos:
        t0 = time.time()
        z = hc.load(who); m = hc.masks(who, z)
        cs = centres(who, z, m)
        print(who, {k: dict(c=np.round(v["c"], 2).tolist(), a=np.round(v["a"], 2).tolist(), b=np.round(v["b"], 2).tolist(),
                            old_area_box=round(v["old_area_box"], 2)) for k, v in cs.items()})
        rb, half = SIZES[who]
        L0 = z["l"].copy(); A0 = r6.normals(z["V"], z["f"])[1]
        for side in list(cs):
            name = f"{who}_{side}"
            cc = centres(who, z, m)[side]          # again after the other brow's cut (face ids change)
            z, m, info, meas = run(z, m, who, name, cs[side]["c"], rb, half, cc["old"])
            meas["centre_working"] = np.round(cc["c"], 3).tolist(); meas["centre_ab"] = [round(float(x), 3) for x in hc.abh(who, cc["c"][None])][:2]
            allm[name] = meas
        hc.save(hc.WORK / f"{who}_h1.npz", z, who)
        np.save(hc.WORK / f"{who}_h1_eye.npy", m["eye"]); np.save(hc.WORK / f"{who}_h1_frame.npy", m["frame"])
        A = r6.normals(z["V"], z["f"])[1]
        allm[f"{who}_mm2_per_colour"] = dict(before=np.round(np.bincount(L0, A0, 6), 3).tolist(),
                                             after=np.round(np.bincount(z["l"], A, 6), 3).tolist(),
                                             faces=[int(len(L0)), int(len(z["l"]))], edges=list(r6.edge_stats(z["f"])))
        print(who, "done", round(time.time() - t0, 1), "s", allm[f"{who}_mm2_per_colour"])
        json.dump(allm, open(hc.WORK / "brow_measure_raw.json", "w"), indent=1)
