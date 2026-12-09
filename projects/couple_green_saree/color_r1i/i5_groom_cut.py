"""r1i try 2 (groom): the designed brow band of i1_seed.py (0.70 mm along the upper pad edge, ends 0.52 / 0.42 mm,
>= 0.30 mm image gap above the frame where the sculpt allows), cut with pipeline/conforming_cut.split (the brief's
fallback) from a smooth per-vertex signed distance to the band outline, instead of face-centroid painting (the
groom's brow region holds long sliver triangles from the r1e cuts: centroid paint made spikes).
  field: signed EDT of the band image (50 px/mm, + inside), Gaussian 1.5 px, sampled at the projected vertices of the
         faces that may change (visible, not eye +0.4 mm, not frame, not cap, skin or this brow's old paint);
  after the cut: those faces -> black if their centroid is inside, this brow's old paint outside -> skin;
  specks < 0.3 mm2 in the brow ball cleaned (r6.clean_specks, the s_brows2 setting), eyes / frame kept.
in : color_r1e/work/final/groom.npz   out: work/groom_i5.npz (+ _eye / _frame / _parent .npy), work/cut.json
usage: i5_groom_cut.py"""
import sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
import r1i_lib as RL
from r1i_lib import hc, r6
import h1_brows as h1
import i1_seed as I1
sys.path.insert(0, str(RL.I.parents[2]))
from pipeline import conforming_cut as CC  # noqa: E402

PPM = I1.PPM

if __name__ == "__main__":
    who = "groom"
    I1.groom_band.per_side = True       # inner-end trim R 0.35 / L 0.65 mm (frame nub at the L inner end)
    z = hc.load(who); m = hc.masks(who, z)
    rb, half = h1.SIZES[who]
    cs = h1.centres(who, z, m)
    V, F, L = z["V"], z["f"].astype(np.int64), z["l"].astype(np.int64)
    eye, frame, cap, src = m["eye"].copy(), m["frame"].copy(), z["cap"].astype(bool), z["src"].copy()
    par = np.arange(len(F))
    info = {}
    for side in ("R", "L"):
        zz = dict(z); zz.update(V=V, f=F, l=L, cap=cap, src=src)
        mm = dict(eye=eye, frame=frame)
        cc = h1.centres(who, zz, mm)[side]
        _, st = I1.groom_band(zz, mm, side, cs[side]["c"], cc["old"], rb, half, {})
        g = I1.groom_band.last
        pr, band, fixed, sel, old = g["pr"], g["band"], g["fixed"], g["sel"], g["old"]
        # old paint pieces < 0.3 mm2 (cut off by the frame mask, not in h1.centres) within 0.8 mm of this brow's old
        # paint also go back to skin (try 2: one such piece made a stub from the L inner end down to the frame)
        from scipy.spatial import cKDTree
        cen0 = V[F].mean(1)
        bl = np.flatnonzero((L == r6.BLACK) & ~frame & ~fixed & ~cap & sel & ~old)
        if len(bl):
            d0, _ = cKDTree(cen0[old]).query(cen0[bl], distance_upper_bound=1.0)
            extra = bl[d0 < 0.8]
            old = old.copy(); old[extra] = True
            info.setdefault("extra_old_faces", {})[side] = int(len(extra))
        sdf = (ndi.distance_transform_edt(band) - ndi.distance_transform_edt(~band)) / PPM
        sdf = ndi.gaussian_filter(sdf, 1.5)
        cen = V[F].mean(1)
        may = sel & ~fixed & ~cap & ((L == r6.SKIN) | old)
        Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 3)
        vi = np.unique(F[may])
        px, py, dz = pr.pix(V[vi])
        inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
        vis = np.zeros(len(vi), bool)
        vis[inb] = dz[inb] - ndi.map_coordinates(Dmin, [py[inb], px[inb]], order=0) < 0.25
        s = np.full(len(V), np.nan)
        s[vi[vis]] = ndi.map_coordinates(sdf, [py[vis], px[vis]], order=1)
        # only faces that may change are cut: vertices shared with fixed faces keep nan unless the face may change
        fv = np.zeros(len(V), bool); fv[F[~may].ravel()] = True
        s[fv & ~np.isin(np.arange(len(V)), F[may].ravel())] = np.nan
        V2, F2, arrs, ncut = CC.split(V, F, s, [L, cap, src, eye, frame, old, par, may])
        L2, cap, src, eye, frame, old2, par, may2 = arrs
        F2 = np.asarray(F2, np.int64); L2 = np.asarray(L2, np.int64)
        c2 = V2[F2].mean(1)
        px, py, dz = pr.pix(c2[may2])
        inb = (px > 0) & (py > 0) & (px < pr.W - 1) & (py < pr.W - 1)
        val = np.full(len(px), -1.0)
        val[inb] = ndi.map_coordinates(sdf, [py[inb], px[inb]], order=1)
        visf = np.zeros(len(px), bool)
        visf[inb] = dz[inb] - ndi.map_coordinates(Dmin, [py[inb], px[inb]], order=0) < 0.25
        idx = np.flatnonzero(may2)
        inside = idx[(val > 0) & visf]
        L2[old2.astype(bool)] = r6.SKIN
        L2[inside] = r6.BLACK
        reg = r6.ball(V2, F2, cs[side]["c"], rb + 1.0) & np.isin(L2, [r6.SKIN, r6.BLACK])
        keep = r6.design_fixed(V2, F2, eye.astype(bool), 0.4) | frame.astype(bool)
        L3 = r6.clean_specks(V2, F2, L2, reg, [r6.SKIN, r6.BLACK], 0.3, keep=keep, log=lambda *a: None)
        info[side] = dict(cut_faces=int(ncut), faces=int(len(F2)), speck_faces=int((L3 != L2).sum()),
                          band={k: v for k, v in st.items() if k not in ("trace", "faces_black", "faces_back_to_skin", "black_mm2", "back_to_skin_mm2")})
        V, F, L = V2, F2, L3
        eye, frame, cap = eye.astype(bool), frame.astype(bool), cap.astype(bool)
        print(side, json.dumps(info[side]))
    zo = dict(z); zo.update(V=V, f=F.astype(z["f"].dtype), l=L.astype(z["l"].dtype), cap=cap, src=src)
    hc.save(RL.WORK / "groom_i5.npz", zo, who)
    np.save(RL.WORK / "groom_i5_eye.npy", eye); np.save(RL.WORK / "groom_i5_frame.npy", frame)
    np.save(RL.WORK / "groom_i5_parent.npy", par)
    # change accounting vs the r1e input through the parent map
    L_in = hc.load(who)["l"].astype(np.int64)
    _, A2 = r6.normals(V, F)
    ch = L != L_in[par]
    a, b, h = hc.abh(who, V[F].mean(1))
    box = (np.abs(a) < 7.6) & (b > 0.3) & (b < 4.2) & (h > -4.0)
    info["edges"] = list(map(int, r6.edge_stats(F)))
    info["changed_mm2_inside_box"] = round(float(A2[ch & box].sum()), 4)
    info["changed_mm2_outside_box"] = round(float(A2[ch & ~box].sum()), 4)
    info["changed_mm2_eye_or_frame"] = round(float(A2[ch & (eye | frame)].sum()), 4)
    info["from_to_mm2"] = {f"{i}->{j}": round(float(A2[ch & (L_in[par] == i) & (L == j)].sum()), 4)
                           for i in range(6) for j in range(6) if (ch & (L_in[par] == i) & (L == j)).any()}
    print(json.dumps({k: v for k, v in info.items() if k not in ("R", "L")}))
    json.dump(info, open(RL.WORK / "cut.json", "w"), indent=1)
