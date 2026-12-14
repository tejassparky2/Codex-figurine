"""r1j phase 2: move an a|b colour boundary onto the sculpted crease next to it (C1 / C5), one listed spot at a time.
The brow method (j2 / j3) for two labels:
  local height map (hmap.Proj along the spot's area-weighted normal, 50 px/mm, half HALF mm, faces within 2.2 x HALF);
  crease = blurred Laplacian (0.04 mm, 1.5 px);  work region R = the a|b boundary within RAD mm of the spot, grown
  BAND mm;  markers = every a / b pixel outside R keeps its label, inside R the pixels more than BAND mm from the
  boundary keep theirs;  watershed of the crease between the markers (min-cut on the crease: the a|b line settles on
  the crease ridge in the band);  a-mask smoothed (Gaussian 0.08 mm);  cut with relief.paint (projected sdf,
  conforming, watertight) on faces of labels a / b that project into R (not protected);  then csmooth sigma SIG on the
  a|b chain near the spot (max deviation 0.15 mm), specks < 0.05 mm2 from the cut.
Protected faces (eye designs, frame, brows, bindi, nath, mask file) never change.
usage: k7_crease_fix.py IN_TAG OUT_TAG spots.json   spots.json: {"groom": [{"at": [x,y,z], "a": 0, "b": 2,
       "name": "...", "rad": 1.5, "band": 0.6}], "bride": [...]}  -> work/<who>_<OUT>.npz (+ masks, parent),
       check/crease_fix_<OUT>.json, work/cfix_<who>_<name>.png (height | crease | before | after)"""
import sys, json
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import j_common as jc
from j_common import hc, r6, hmap, relief

IN, OUT, SJ = sys.argv[1:4]
P = jc.PPM
HALF, SIG = 3.0, 0.35
SMOOTH = 0.12
T_NEW = 2.0            # crease value the moved line must reach (brow foot rings 4-10, flat noise < 1.5)
S = json.load(open(SJ))


def fix_one(z, m, prot, who, sp, log):
    V, F, L = z["V"], z["f"], z["l"]
    cen = V[F].mean(1); N, A = r6.normals(V, F)
    at = np.asarray(sp["at"], float); a, b = int(sp["a"]), int(sp["b"])
    rad, band = float(sp.get("rad", 1.5)), float(sp.get("band", 0.6))
    k = np.linalg.norm(cen - at, axis=1) < 1.0
    n = (N[k] * A[k, None]).sum(0); n /= np.linalg.norm(n)
    up = [0, 0, 1] if abs(n[2]) < 0.9 else [1, 0, 0]
    half = max(HALF, rad + 1.5)
    sel = r6.ball(V, F, at, half * 2.2, cen)
    pr = hmap.Proj(V, F, at, n, up, half, P, sel)
    ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0)
    Lim = np.where(ok, L[fid], -1); pim = ok & prot[fid]
    cr = hmap.crease(pr.H, P, 0.04)
    cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 10).astype(np.float32), (0, 0), 1.5)
    isA, isB = Lim == a, Lim == b
    bd = (isA & ndi.binary_dilation(isB)) | (isB & ndi.binary_dilation(isA))
    px, py, _ = pr.pix(at[None]); yy, xx = np.mgrid[0:pr.W, 0:pr.W]
    near = (xx - px[0]) ** 2 + (yy - py[0]) ** 2 < (rad * P) ** 2
    R = ndi.binary_dilation(bd & near, iterations=int(band * P)) & (isA | isB) & ~pim
    if R.sum() < 50:
        log(f"  {sp['name']}: no a|b boundary in the map"); return z, dict(name=sp["name"], skipped="no boundary")
    dB = ndi.distance_transform_edt(~bd) / P
    mk = np.zeros(Lim.shape, np.int32)
    keep = ~R | (dB > band)
    mk[keep & isA] = 1; mk[keep & isB] = 2
    mk[~ok | (~isA & ~isB)] = 3
    W = watershed(cr, mk)
    newA = (W == 1)
    sm = ndi.gaussian_filter(newA.astype(np.float32), SMOOTH * P) > 0.5   # 0.08 left 0.1 mm white fingers between mala beads
    newA = np.where(R, sm, isA)
    moved = R & (newA != isA)
    info = dict(name=sp["name"], pair=[a, b], moved_px_mm2=round(float(moved.sum()) / P ** 2, 3),
                crease_at_old=round(float(np.median(cr[bd & near])), 2) if (bd & near).any() else None)
    # new boundary pixels: crease there
    nbd = R & ((newA & ndi.binary_dilation(~newA & (isA | isB))) | (~newA & ndi.binary_dilation(newA)))
    info["crease_at_new"] = round(float(np.median(cr[nbd])), 2) if nbd.any() else None
    mode = sp.get("mode", "crease")
    cn, co = info["crease_at_new"] or 0.0, info["crease_at_old"] or 0.0
    if mode == "crease" and (not moved.any() or cn < T_NEW or cn < co + (1.0 if co < T_NEW else 0.0)):
        # no crease to move onto (the stole border on the flat stole: crease 0.0 before and after, the watershed only
        # reshaped it): refuse; a designed line there is mode "smooth".  A line already on a crease (old >= T_NEW)
        # may move only if the new line is at least as strong.
        info["skipped"] = "no crease reached" if cn < T_NEW else "already on the crease"
        log(f"  {sp['name']}: {json.dumps(info)}"); return z, info
    if mode == "smooth":
        # no crease: a designed smooth line = the a-mask smoothed in the projection (Gaussian sm_mm, notches and
        # spikes narrower than ~1.5 x sm_mm go), only inside R
        smA = ndi.gaussian_filter(isA.astype(np.float32), float(sp.get("sm_mm", 0.25)) * P) > 0.5
        newA = np.where(R, smA, isA); moved = R & (newA != isA)
        info["moved_px_mm2"] = round(float(moved.sum()) / P ** 2, 3)
    Rf = np.zeros(len(F), bool); Rf[np.unique(pr.ids[R & ok])] = True
    # 3D limit too: a face far in depth can project into R (bride j2 first run: 4 skin faces under the jaw, 7 mm above
    # the neckline window, turned red, 0.0023 mm2)
    may = Rf & np.isin(L, [a, b]) & ~prot & ~z["cap"].astype(bool) & r6.ball(V, F, at, rad + band + 0.5, cen)
    d = dict(v=V, f=F, l=L, cap=z["cap"].astype(bool), src=z["par"], protect=(m["eye"].astype(np.int8) | (2 * m["frame"].astype(np.int8))),)
    pm = prot.astype(np.int8)
    d["protect"] = d["protect"] | (4 * pm)
    if moved.any():
        d2, added = relief.paint(d, pr, newA & (isA | isB), 0.5, a, b, may, P, tol=0.12, log=log, deep=0.6)
    else:
        d2, added = d, 0
    V2, F2, L2 = d2["v"], d2["f"], d2["l"]
    info["faces_added"] = int(added)
    # csmooth on the moved chain
    cen2 = V2[F2].mean(1)
    prot2 = (d2["protect"] & 4) > 0
    mayc = r6.ball(V2, F2, at, rad + 0.8, cen2) & np.isin(L2, [a, b]) & ~prot2
    if not mayc.any():                                   # PORT: nothing left to smooth (all moved faces protected / cap)
        log(f"  {sp['name']}: csmooth skipped (no a|b faces)"); mayc = None
    d3, ci = (dict(d2, protect=prot2), {}) if mayc is None else jc.csmooth.smooth_line(dict(d2, protect=prot2), mayc, a, b, sigma=float(sp.get("sigma", SIG)), band=0.3, min_len=0.6,
                                    select=jc.csmooth.near_anchors([at], tol=rad, min_len=0.6), fixed=prot2 | d2["cap"],
                                    name=sp["name"], log=log, max_dev=float(sp.get("max_dev", 0.15)), artefact=0.05)
    info["csmooth"] = {k_: v for k_, v in ci.items() if k_ != "chains"}
    Vn, Fn = d3["v"], d3["f"]
    _, An = r6.normals(Vn, Fn)
    z = dict(z); z.update(V=Vn, f=Fn, l=d3["l"], cap=d3["cap"], par=d3["src"])
    # masks are re-derived from the parent map (src) by the caller
    # picture
    after = np.where(R, newA, isA)
    col = lambda M_: np.where(M_[..., None], np.array([60, 60, 220], np.uint8), np.array([200, 200, 200], np.uint8))
    im = [hmap.vis(pr.H), hmap.vis(cr, 0, 4), col(isA), col(after)]
    for x in im:
        hmap.contour(x, R, (0, 200, 0)); hmap.contour(x, isA & (isA | isB), (255, 0, 255))
    c0 = max(int(py[0] - rad * P * 1.6), 0); c1 = int(py[0] + rad * P * 1.6); r0 = max(int(px[0] - rad * P * 1.6), 0); r1 = int(px[0] + rad * P * 1.6)
    cv2.imwrite(str(jc.WORK / f"cfix_{who}_{sp['name']}.png"), np.concatenate([x[c0:c1, r0:r1] for x in im], 1))
    log(f"  {sp['name']}: {json.dumps(info)}")
    return z, info


if __name__ == "__main__":
    rep = {}
    import os
    for who in os.environ.get("K7_WHO", "groom bride").split():
        z, m = jc.load_j(who, IN)
        par = np.load(jc.WORK / f"{who}_{IN}_parent.npy")
        if len(par) != len(z["f"]):                   # PORT: j3 wrote the brow-cut parent map; restart it here
            par = np.arange(len(z["f"]), dtype=np.int64)
        pf = jc.WORK / f"{who}_{IN}_protect.npy"
        prot = np.load(pf) if pf.exists() else (m["eye"] | m["frame"])
        z["par"] = np.arange(len(z["f"]), dtype=np.int64)
        eye_par, frame_par, prot_par = m["eye"], m["frame"], prot
        rep[who] = []
        for sp in S.get(who, []):
            z, info = fix_one(z, {"eye": eye_par[z["par"]], "frame": frame_par[z["par"]]}, prot_par[z["par"]], who, sp, print)
            rep[who].append(info)
        q = z.pop("par")
        z["src"] = np.asarray(z["src"])[q]          # PORT: the v8 save rebuilds person / protect / parent from src
        m2 = {"eye": eye_par[q], "frame": frame_par[q]}
        jc.save_j(who, OUT, z, m2, extra={"parent": par[q], "parent_prev": q, "protect": prot_par[q]})
        print(who, "edges", r6.edge_stats(z["f"]), flush=True)
    fo = jc.CHK / f"crease_fix_{OUT}.json"
    old = json.load(open(fo)) if fo.exists() else {}
    old.update(rep); json.dump(old, open(fo, "w"), indent=1, default=float)
