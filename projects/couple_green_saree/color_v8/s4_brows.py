"""color_v8 s4 brows (stage 4, owner 2026-12-14 "fix eyes ebrowe and Haier exges", coordinator: CLAY IS THE TARGET):
b1_brows.py (whole-pad tracer) re-run with the TAILS: map window 6.6 x 3.6 mm (b1 4.6 x 2.8 cut the tails at the map
edge), growth limit GROWMAX 0.45 -> S4_GROW (default 3.2 mm: the whole ridge, tails included), the ridge kept away from
the upper-lid object (eye protect + white grown 0.30 mm), SIG 0.35 (C5 csmooth range 0.35-0.5), and every printed part
>= WMIN 0.42 mm wide (medial axis grown to 0.21 mm radius inside the ridge grown 0.12 mm).  Only skin|black of this
person change.  ---- b1 header follows ----
color_v8 b1: brows = the WHOLE sculpted pad (owner 2026-12-12 "trace the geometry and color as we do"; PROVEN C5,
registry GAP row: whole pad + crease min-cut + csmooth, color_r1j j1..j3), rebuilt compactly for the new mesh:
per brow, a height map along the brow's own normal (embree rays, PPM px/mm) ->
  base   = deg-3 polynomial surface fitted to the forehead/lid ring OUTSIDE the grown brow paint (no pad inside);
  relief = H - base; plateau = 60th pct of relief on the face_trace brow core;
  inner marker = relief > CORE x plateau (piece touching the old brow); outer = relief < 0.15 x plateau, eye protect,
                 hair (old black that is not this brow), > OUTER mm beyond the core;
  outline = watershed on the CREASE map (concave curvature) between the markers = the pad's foot crease (min-cut);
  designed line = the outline smoothed along its arc length (Gaussian SIG mm, closed) = csmooth in 2D;
  cut = signed distance of that curve sampled at every vertex VISIBLE in the map (|h - H| < VIS mm), zero level cut
        conformingly (face_trace.cut_split, watertight), inside -> black, old brow paint outside -> skin.
Eyes (white/iris/lash = protect), glasses frame (groom) and hair never change.
usage: b1_brows.py in.npz out.npz [who ...]   -> work/b1.json + renders/b1_<who>_<side>.png (H | relief | crease)"""
import sys, json
from pathlib import Path
H0 = Path(__file__).resolve().parent
sys.path.insert(0, str(H0))
import numpy as np, v8
import cv2, trimesh
from scipy import ndimage as ndi
from skimage.segmentation import watershed
from face_trace import cut_split

import os
PPM, CORE, OUTER, SIG, VIS = 50, 0.45, 0.50, float(os.environ.get("S4_SIG", "0.35")), 0.50   # r5: VIS 0.10 -> 0.50 (the clay brow strands hid vertices from the map -> jagged paint)
TOPHAT, FOOT, GROWMAX = float(os.environ.get("S4_TOPHAT", "0.5")), float(os.environ.get("S4_FOOT", "0.35")), float(os.environ.get("S4_GROW", "3.2"))
WMIN = float(os.environ.get("S4_WMIN", "0.42")); EYEPAD = float(os.environ.get("S4_EYEPAD", "0.30"))
OPEN_R = float(os.environ.get("S4_OPEN_R", "0.15"))   # 4b: brow inner-end hook (0 = off)
HOOK_D = float(os.environ.get("S4_HOOK_D", "0.10"))   # 4b r2: shaved pieces farther than this from the opened pad = hook
PROBE = os.environ.get("S4_PROBE") == "1"; EYER = float(os.environ.get("S4_EYER", "2.3")); OLDF = float(os.environ.get("S4_OLDF", "0.15"))          # r2: top-hat disc radius (mm, > half the pad width), foot = FOOT x plateau
z = dict(np.load(sys.argv[1])); OUT = sys.argv[2]
WHO = sys.argv[3:] or ["bride"]   # groom: brows sit under/behind the frame bar; r3 traced a hook through the lens -> kept face_trace
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
arrays_keys = [k for k in ("parent", "s4frame") if k in z]
hd = v8.heads()
rep = {}
GL = np.zeros(len(F), bool)
_g = H0 / "work/glasses_glasses.npy"
if "s4frame" in z:
    GL = z["s4frame"].astype(bool)   # s4: his frame (f2 thickness mask on final.npz, carried through the cuts)
from PIL import Image



def longest_path(sk):
    """the longest geodesic path of a skeleton (two BFS sweeps on the 8-connected pixel graph)"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import shortest_path
    ys, xs = np.nonzero(sk)
    if len(ys) < 3:
        return sk
    idm = -np.ones(sk.shape, np.int64); idm[ys, xs] = np.arange(len(ys))
    r, c = [], []
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        y2, x2 = ys + dy, xs + dx
        okk = (y2 >= 0) & (y2 < sk.shape[0]) & (x2 >= 0) & (x2 < sk.shape[1])
        j = np.full(len(ys), -1); j[okk] = idm[y2[okk], x2[okk]]
        m = j >= 0; r.append(np.arange(len(ys))[m]); c.append(j[m])
    r = np.concatenate(r); c = np.concatenate(c)
    G = coo_matrix((np.ones(len(r)), (r, c)), shape=(len(ys), len(ys))).tocsr()
    d0 = shortest_path(G, directed=False, unweighted=True, indices=0)
    d0[~np.isfinite(d0)] = -1; a_ = int(np.argmax(d0))
    da, pred = shortest_path(G, directed=False, unweighted=True, indices=a_, return_predecessors=True)
    da[~np.isfinite(da)] = -1; b_ = int(np.argmax(da))
    out = np.zeros_like(sk); k = b_
    while k >= 0:
        out[ys[k], xs[k]] = True; k = pred[k]
    return out

def fnorm(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); a = np.linalg.norm(n, axis=1)
    return n / np.maximum(a[:, None], 1e-12), a / 2


for who in WHO:
    pid = 0 if who == "groom" else 1
    h = hd[who]; o = np.asarray(h["origin"]); R = np.asarray(h["right"]); U = np.asarray(h["up"]); N = np.asarray(h["normal"])
    D = h["interocular_mm"]
    for side, sgn in (("L", -1), ("R", 1)):
        c = V[F].mean(1); rel = c - o; u, v, n = rel @ R, rel @ U, rel @ N
        # old brow paint (face_trace): black, this person, above the eye, beside the midline, not protect
        if len(GL) != len(F):
            GL = np.r_[GL, np.zeros(len(F) - len(GL), bool)]
        box = (per == pid) & (sgn * u > 0.3) & (sgn * u < 0.85 * D) & (v > 0.2 * D) & (v < 0.6 * D) & (n > -0.4 * D)
        old = box & (L == v8.BLACK) & ~GL
        # keep only the biggest connected piece near the eye column (face_trace brow), not temple hair
        cu = (c[old] - o) @ R
        if old.sum():
            ucen = np.median(cu); old &= (np.abs(u - ucen) < 3.5)
        nrm, ar = fnorm(V, F)
        if ar[old].sum() < 0.5:
            rep[f"{who}_{side}"] = {"status": "no old brow paint"}; print(who, side, "no old brow paint"); continue
        cb = (c[old] * ar[old, None]).sum(0) / ar[old].sum()
        nb = (nrm[old] * ar[old, None]).sum(0); nb /= np.linalg.norm(nb)
        ea = R - nb * (R @ nb); ea /= np.linalg.norm(ea); eb = np.cross(nb, ea)
        HA, HB = 6.6, 3.6
        W_, H_ = int(2 * HA * PPM), int(2 * HB * PPM)
        aa = (np.arange(W_) + 0.5) / PPM - HA; bb = HB - (np.arange(H_) + 0.5) / PPM
        A, B = np.meshgrid(aa, bb)
        near = (np.linalg.norm(c - cb, axis=1) < 9.5) & (per == pid) & ~GL[:len(F)]   # s4: the brow seen THROUGH his frame
        sub = np.flatnonzero(near)
        tm = trimesh.Trimesh(V, F[sub], process=False)
        org = cb + A.ravel()[:, None] * ea + B.ravel()[:, None] * eb + nb * 6
        loc, ri, ti = tm.ray.intersects_location(org, np.tile(-nb, (len(org), 1)), multiple_hits=False)
        Hm = np.full(len(org), np.nan); Hm[ri] = (loc - cb) @ nb
        Fid = np.full(len(org), -1); Fid[ri] = sub[ti]
        Hm = Hm.reshape(H_, W_); Fid = Fid.reshape(H_, W_)
        ok = Fid >= 0
        Lim = np.where(ok, L[np.maximum(Fid, 0)], -1)
        oldm = ok & old[np.maximum(Fid, 0)]
        # r3: face_trace marks a wide protect round the brows too; only the EYE protect (below 0.18 D) is kept fixed
        fidc = np.maximum(Fid, 0)
        # s4: eye object only = white + protected black within EYER mm of the iris centre (face_trace's protect band
        #     reaches up over the brow TAIL: it blocked the tails in b1)
        FRJ = json.load(open(H0 / "work/frames.json"))[who]
        irs = [np.asarray(FRJ["eye_l_3d"]), np.asarray(FRJ["eye_r_3d"])]
        deye = np.min([np.linalg.norm(c - e_, axis=1) for e_ in irs], 0)
        eyeobj = (L == v8.WHITE) | (prot & (L == v8.BLACK) & (deye < EYER))
        protm = ok & (eyeobj[fidc] | GL[fidc])
        protm = ndi.binary_dilation(protm, iterations=int(EYEPAD * PPM))
        hairm = ok & (Lim == v8.BLACK) & ~oldm
        # r2: relief = top-hat (H minus its grey opening with a disc wider than the pad, C2b) -- the polynomial base +
        # crease watershed of r1 shrank the pads to their core (renders/b1_bride_L_r1.png)
        Hf = np.where(np.isfinite(Hm), Hm, np.nanmin(Hm))
        rr = int(TOPHAT * PPM); yy, xx = np.ogrid[-rr:rr + 1, -rr:rr + 1]; disk = (xx * xx + yy * yy) <= rr * rr
        base = ndi.grey_opening(Hf, footprint=disk)
        base = ndi.gaussian_filter(base, 0.15 * PPM)
        relf = np.where(ok, Hm - base, np.nan)
        core0 = ndi.binary_erosion(oldm, iterations=int(0.15 * PPM))
        pl = float(np.nanpercentile(relf[core0 if core0.sum() > 50 else oldm], 60))
        cand = ok & (np.nan_to_num(relf, nan=-9) > FOOT * pl) & ~protm & ~(hairm & ~oldm)
        # r4: the pad may grow at most GROWMAX mm beyond the face_trace brow (r3 bride R ran down the lid fold)
        cand &= ndi.binary_dilation(oldm, iterations=int(GROWMAX * PPM))
        lab_, nl = ndi.label(cand)
        hit = np.unique(lab_[oldm & cand]); hit = hit[hit > 0]
        if not len(hit):
            rep[f"{who}_{side}"] = {"status": "no pad", "plateau": pl}; print(who, side, "no pad, plateau", pl); continue
        sizes = ndi.sum(np.ones_like(lab_), lab_, hit); keepl = hit[np.argmax(sizes)]
        Bm = ndi.binary_fill_holes(lab_ == keepl)
        # s4 union: the face_trace brow where it sits on the pad (1.0 mm top-hat relief > OLDF x its plateau: the broad,
        # low inner end that the 0.5 mm top-hat drops) + the narrow ridge (tails).  Largest piece.
        rb_ = int(1.0 * PPM); yy2, xx2 = np.ogrid[-rb_:rb_ + 1, -rb_:rb_ + 1]
        baseB = ndi.gaussian_filter(ndi.grey_opening(Hf, footprint=(xx2 * xx2 + yy2 * yy2) <= rb_ * rb_), 0.15 * PPM)
        relB = np.where(ok, Hm - baseB, np.nan)
        plB = float(np.nanpercentile(relB[core0 if core0.sum() > 50 else oldm], 60))
        Bm = Bm | (oldm & (np.nan_to_num(relB, nan=-9) > OLDF * plB) & ~protm)
        Bm = ndi.binary_fill_holes(ndi.binary_closing(Bm, iterations=int(0.06 * PPM)))
        lbB, nB = ndi.label(Bm); Bm = lbB == 1 + int(np.argmax(ndi.sum(Bm, lbB, range(1, nB + 1))))
        Bm = ndi.binary_opening(Bm, iterations=2)
        # WMIN: medial axis grown to WMIN/2 radius, kept inside the ridge grown 0.12 mm (thin tail tips print >= WMIN)
        from skimage.morphology import skeletonize
        sk = skeletonize(Bm)
        if OPEN_R > 0:
            # 4b: the inner-end HOOK (a short side branch of the pad): keep only the skeleton's longest path (the brow
            # arc, both tails), open the pad with a OPEN_R disc (drops protrusions narrower than 2 OPEN_R) and let the
            # WMIN tube on the main path give the thin tails back
            sk_main = longest_path(sk)        # the brow arc tail-to-inner-end (keeps the thin tail tip)
            ro = max(1, int(round(OPEN_R * PPM))); yo, xo = np.ogrid[-ro:ro + 1, -ro:ro + 1]
            Bo = ndi.binary_opening(Bm, structure=(xo * xo + yo * yo) <= ro * ro)
            lbO, nO = ndi.label(Bo)
            if nO > 1:
                Bo = lbO == 1 + int(np.argmax(ndi.sum(Bo, lbO, range(1, nO + 1))))
            # 4b r2: the opening also shaved the whole outline (as-printed brow survival 0.871 -> 0.846): give back every
            # shaved piece that stays within HOOK_D of the opened pad; only pieces reaching further (the hook) are dropped
            dO_ = ndi.distance_transform_edt(~Bo) / PPM
            lbS, nS = ndi.label(Bm & ~Bo)
            if nS:
                far = ndi.maximum(dO_, lbS, range(1, nS + 1))
                keep = np.flatnonzero(np.asarray(far) < HOOK_D) + 1
                Bo = Bo | np.isin(lbS, keep)
            Bm = Bo
            # 4b r2: WMIN tube on the arc + on every branch of the hook-free pad (main-path-only thinned the brows)
            sk = sk_main | skeletonize(Bm)
        thick = ndi.distance_transform_edt(~sk) <= WMIN / 2 * PPM
        Bm = Bm | (thick & ndi.binary_dilation(Bm, iterations=int(0.12 * PPM)) & ~protm)
        Hs = ndi.gaussian_filter(Hf, 0.06 * PPM); crease = ndi.laplace(Hs)
        # designed line: smooth the outline along its arc length (closed), then refill
        cn, _ = cv2.findContours(Bm.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cc = max(cn, key=len)[:, 0, :].astype(float)
        cs = np.stack([ndi.gaussian_filter1d(cc[:, i], SIG * PPM, mode="wrap") for i in range(2)], 1)
        Bs = np.zeros(Hm.shape, np.uint8); cv2.fillPoly(Bs, [np.round(cs * 8).astype(np.int32)], 1, shift=3)
        Bs = Bs.astype(bool) & ~protm & ndi.binary_dilation(oldm, iterations=int((GROWMAX + 0.3) * PPM))
        Bs = Bs | (ndi.binary_dilation(sk, iterations=int(WMIN / 2 * PPM)) & ~protm & ndi.binary_dilation(Bm, iterations=int(0.12 * PPM)))
        sdf = (ndi.distance_transform_edt(~Bs) - ndi.distance_transform_edt(Bs)) / PPM
        # per-vertex field: vertices visible in the map (|h - H| < VIS)
        vs = np.unique(F[near]); q = V[vs] - cb
        qa, qb, qh = q @ ea, q @ eb, q @ nb
        ii = np.round((HB - qb) * PPM - 0.5).astype(int); jj = np.round((qa + HA) * PPM - 0.5).astype(int)
        inside = (ii >= 0) & (ii < H_) & (jj >= 0) & (jj < W_)
        s = np.full(len(V), np.nan)
        hv = np.full(len(vs), np.nan); hv[inside] = Hm[ii[inside], jj[inside]]
        vis = inside & (np.abs(qh - hv) < VIS)
        # bilinear sample of the sdf
        from scipy.ndimage import map_coordinates
        sv = map_coordinates(sdf, [(HB - qb) * PPM - 0.5, (qa + HA) * PPM - 0.5], order=1, mode="nearest")
        s[vs[vis]] = sv[vis]
        if PROBE:
            def _n(x):
                x = np.nan_to_num(x, nan=np.nanmin(x)); return ((x - x.min()) / max(x.max() - x.min(), 1e-9) * 255).astype(np.uint8)
            tl = []
            for img in (Hm, np.clip(relf, -0.1, 2 * pl), crease):
                im = cv2.cvtColor(_n(img), cv2.COLOR_GRAY2BGR)
                for mk_, col in ((oldm, (0, 0, 255)), (Bs, (255, 255, 0)), (protm, (0, 160, 255))):
                    cn2, _ = cv2.findContours(mk_.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                    cv2.drawContours(im, cn2, -1, col, 1)
                tl.append(im)
            cv2.imwrite(str(H0 / f"renders/s4probe/brow_{who}_{side}.png"), np.vstack(tl)); print(who, side, "plateau", pl, "Bs mm2", Bs.sum() / PPM ** 2); continue
        nf0 = len(F)
        extra = [L, per, prot, GL, old.astype(np.int64)] + [z[k].astype(np.int64) for k in arrays_keys]
        V, F, outa, ncut = cut_split(V, F, s, extra)
        L, per, prot, GL, oldc = outa[0], outa[1].astype(np.int64), outa[2].astype(bool), outa[3].astype(bool), outa[4].astype(bool)
        for k, arr in zip(arrays_keys, outa[5:]):
            z[k] = arr
        s = np.concatenate([s, np.zeros(len(V) - len(s))])   # r6: new cut vertices lie ON the zero level (NaN here left the whole edge band unpainted = jagged)
        sf = np.nanmean(s[F], axis=1) if False else np.where(np.isfinite(s[F]).all(1), s[F].mean(1), np.nan)
        c = V[F].mean(1); rel = c - o; u, v, n = rel @ R, rel @ U, rel @ N
        box = (per == pid) & (sgn * u > 0.2) & (sgn * u < 1.0 * D) & (v > 0.08 * D) & (v < 0.7 * D) & (n > -0.6 * D)
        if len(GL) != len(F):
            GL = np.r_[GL, np.zeros(len(F) - len(GL), bool)]
        oldF = box & (L == v8.BLACK) & ~GL & (v > 0.2 * D)
        nrm2, ar2 = fnorm(V, F)
        # faces of the old brow (by position near the brow centre) outside the new pad -> skin; inside -> black
        near2 = box & (np.linalg.norm(c - cb, axis=1) < 6.8) & np.isin(L, [v8.SKIN, v8.BLACK])
        newb = near2 & (sf < 0) & ~(prot & (v < 0.18 * D)) & ~GL & (L != v8.WHITE)
        # s4: only THIS brow's old paint (carried through the cut) within 0.8 mm of the new pad -> skin (never hair)
        to_skin = near2 & oldF & oldc & (sf >= 0) & (sf < 0.8) & np.isfinite(sf)
        before = float(ar2[oldF & near2].sum())
        L[to_skin] = v8.SKIN; L[newb] = v8.BLACK
        prot[newb] = True
        area_new = float(ar2[newb].sum())
        # widths of the new brow along a (from the 2D mask)
        cols = Bs.sum(0) / PPM; colsk = cols[cols > 0]
        r_ = {"plateau_mm": round(pl, 3), "pad_area_2d_mm2": round(float(Bs.sum()) / PPM ** 2, 3), "length_mm": round(len(colsk) / PPM, 2),
              "mean_w_mm": round(float(colsk.mean()), 3) if len(colsk) else 0, "max_w_mm": round(float(colsk.max()), 3) if len(colsk) else 0,
              "old_brow_mm2": round(before, 3), "new_brow_mm2": round(area_new, 3), "cut_faces": int(ncut),
              "to_skin_faces": int(to_skin.sum())}
        rep[f"{who}_{side}"] = r_; print(who, side, r_)
        # map picture: H | relief | crease with old (red) and new (cyan) outlines
        def norm(x):
            x = np.nan_to_num(x, nan=np.nanmin(x)); return ((x - x.min()) / max(x.max() - x.min(), 1e-9) * 255).astype(np.uint8)
        tiles = []
        for img in (Hm, relf, crease):
            im = cv2.cvtColor(norm(img), cv2.COLOR_GRAY2BGR)
            for mk_, col in ((oldm, (0, 0, 255)), (Bs, (255, 255, 0))):
                cn2, _ = cv2.findContours(mk_.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                cv2.drawContours(im, cn2, -1, col, 1)
            tiles.append(im)
        cv2.imwrite(str(H0 / f"renders/s4_brows_{who}_{side}.png"), np.vstack(tiles))
# (s4: brows_glasses.npy not rewritten)
z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), person=per.astype(np.int8), protect=prot)
np.savez(OUT, **z)
json.dump(rep, open(H0 / "work/s4_brows.json", "w"), indent=1)
