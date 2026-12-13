"""D (bride): brows = sculpted pad + painted brow, CLOSED 0.15 mm (encloses the crest teeth), Gaussian 0.07 mm
outline, conforming cut (l1_clay.brow_pad masks, hmap.Proj.vfield).  Eyes: white outside the sculpted opening (+TOL)
-> black on the upper margin (<= 0.25 mm above the opening), skin elsewhere (l1_clay.eye_open).
usage: m3_bride.py IN OUT"""
import sys, os, json, time
import numpy as np
from scipy import ndimage as ndi
import m_common as mc
import m_cut as mk
sys.path.insert(0, str(mc.JOBD / "color_r1k"))
import l1_clay as l1  # noqa
CLOSE = float(os.environ.get("CLOSE", 0.15)); SIG = float(os.environ.get("SIG", 0.07))
tin, tout = sys.argv[1], sys.argv[2]
who = "bride"
z, m = mc.load_li(who) if tin == "li" else mc.load_m(who, tin)
PPM = l1.PPM
info = {}
disk = lambda r: (lambda k: (np.add.outer(np.arange(-k, k + 1) ** 2, np.arange(-k, k + 1) ** 2) <= k * k))(int(round(r * PPM)))
for side in ("R", "L"):
    L = z["l"]
    pr, d, inf = l1.brow_pad(z, m, who, side, L)
    tgt = (d["pad"] | d["painted"]) & d["box"] & ~d["hair"]
    tgt = ndi.binary_closing(np.pad(tgt, 20), structure=disk(CLOSE))[20:-20, 20:-20]
    tgt = ndi.binary_fill_holes(tgt)
    lb, k = ndi.label(tgt)
    if k > 1:
        tgt = lb == (1 + int(np.argmax(ndi.sum(tgt, lb, range(1, k + 1)))))
    g = ndi.gaussian_filter(tgt.astype(float), SIG * PPM)
    hair_f = np.zeros(len(z["f"]), bool); hair_f[np.unique(pr.ids[d["hair"] & (pr.ids >= 0)])] = True
    a, b, h = mc.hc.abh(who, z["V"][z["f"]].mean(1))
    s_ = -1 if side == "R" else 1
    allow = (s_ * a > 0.8) & (s_ * a < 8.0) & (b > 0.6) & (b < 4.6) & (h > -4) & np.isin(L, [mc.SKIN, mc.BLACK]) & ~m["eye"] & ~hair_f
    s = pr.vfield(z["V"], z["f"], g - 0.5, allow)
    before = dict(black_px=int((d["Lim"] == mc.BLACK)[d["box"]].sum()), unc=float((d["pad"] & (d["Lim"] == mc.SKIN)).sum() / PPM ** 2))
    z, m, inf2 = mk.field_cut(z, m, s, allow, mc.BLACK, mc.SKIN, speck=0.03, name=f"brow {side}")
    # faces of the zone the front map does not see (crest-tooth sides, pad walls under the teeth): label from the
    # target at their centroid's pixel (no depth test), so no skin stripes are left between black teeth
    reg = inf2["region"]; F2 = z["f"]; sv = np.full(len(z["V"]), np.nan); sv[:len(s)] = s
    unseen = reg & ~np.isfinite(sv[F2]).all(1)
    if unseen.any():
        Cu = z["V"][F2[unseen]].mean(1); px, py, _ = pr.pix(Cu)
        gv = ndi.map_coordinates(g, [py, px], order=1, mode="nearest")
        Lz = z["l"].copy(); idx = np.flatnonzero(unseen)
        Lz[idx[gv > 0.5]] = mc.BLACK; Lz[idx[gv <= 0.5]] = mc.SKIN
        _, ar_ = mk.r6.normals(z["V"], F2); inf2["unseen_changed_mm2"] = round(float(ar_[Lz != z["l"]].sum()), 3); z["l"] = Lz
    info[f"brow_{side}"] = dict(target_mm2=round(float(tgt.sum()) / PPM ** 2, 3), pad_unc_before=round(before["unc"], 3),
                                **{k_: v for k_, v in inf2.items() if k_ != "region"})
# eyes (EYES=0: keep the li eyes; the opening cut shattered the long corner triangles, see REPORT)
eg = l1.eye_geo(who)
for side in (("R", "L") if os.environ.get("EYES", "1") == "1" else ()):
    L = z["l"]
    pr, d, inf = l1.eye_open(z, m, who, side, L, eg)
    W = d["open"]; tol = max(1, int(round(l1.TOL * PPM)))
    Wo = ndi.binary_dilation(W, iterations=tol)
    g = ndi.gaussian_filter(Wo.astype(float), 0.03 * PPM)
    A, Bb = d["A"], d["B"]
    # upper margin: pixels above the opening within 0.25 mm of it
    ys, xs = np.nonzero(W)
    up_band = ndi.binary_dilation(W, iterations=int(0.25 * PPM)) & ~W
    # above = the pixel is above the opening's centre line at its column
    colmid = np.full(W.shape[1], np.nan)
    for x in np.unique(xs):
        colmid[x] = ys[xs == x].mean()
    yy = np.arange(W.shape[0])[:, None]
    above = yy < np.nan_to_num(colmid[None, :], nan=-1)
    fid = np.maximum(pr.ids, 0)
    wf = (pr.ids >= 0) & (L[fid] == mc.WHITE) & ~Wo
    up_f = np.zeros(len(L), bool); up_f[np.unique(pr.ids[wf & up_band & above])] = True
    eyebox = np.zeros(len(L), bool); eyebox[np.unique(pr.ids[pr.ids >= 0])] = True
    white_out_mm2 = float(wf.sum()) / PPM ** 2
    for upper, lab in ((True, mc.BLACK), (False, mc.SKIN)):
        grp = up_f if upper else ~up_f
        allow = eyebox & (z["l"] == mc.WHITE) & grp
        if len(allow) != len(z["f"]):
            allow = np.r_[allow, np.zeros(len(z["f"]) - len(allow), bool)]
        s = pr.vfield(z["V"], z["f"], g - 0.5, allow)
        z, m, inf2 = mk.field_cut(z, m, s, allow, mc.WHITE, lab, speck=0.01, name=f"eye {side} -> {mk.mc_name(lab)}")
        info[f"eye_{side}_{mk.mc_name(lab)}"] = {k_: v for k_, v in inf2.items() if k_ != "region"}
        eyebox = np.r_[eyebox, np.zeros(len(z["f"]) - len(eyebox), bool)]; up_f = np.r_[up_f, np.zeros(len(z["f"]) - len(up_f), bool)]
    info[f"eye_{side}"] = dict(white_on_lid_before_mm2=round(white_out_mm2, 3))
# lash outline (C3: never the serrated lid sculpt): lash black vs skin outside the opening = closed LCL mm + Gaussian
# LSG mm outline, conforming cut; the opening (white / iris) is not touched
LCL = float(os.environ.get("LCL", 0.10)); LSG = float(os.environ.get("LSG", 0.05))
for side in (("R", "L") if os.environ.get("LASH", "1") == "1" else ()):
    L = z["l"]
    pr, d, inf = l1.eye_open(z, m, who, side, L, eg)
    W = d["open"]; Wg = ndi.binary_dilation(W, iterations=int(0.06 * PPM))
    fid = np.maximum(pr.ids, 0); ok = pr.ids >= 0
    blk = ok & (L[fid] == mc.BLACK)
    lb, k = ndi.label(blk & ~W)
    if k == 0:
        continue
    touch = np.unique(lb[ndi.binary_dilation(W, iterations=int(0.12 * PPM)) & (lb > 0)])
    if len(touch) == 0:
        continue
    sz = ndi.sum(blk, lb, touch); lash = lb == int(touch[int(np.argmax(sz))])
    info[f"lash_{side}_px_mm2"] = round(float(lash.sum()) / PPM ** 2, 3)
    tgt = ndi.binary_closing(np.pad(lash | (W & blk), 20), structure=disk(LCL))[20:-20, 20:-20] | lash
    g = ndi.gaussian_filter(tgt.astype(float), LSG * PPM)
    near = ndi.binary_dilation(lash, iterations=int(0.25 * PPM)) & ~Wg
    zf = np.zeros(len(L), bool); zf[np.unique(pr.ids[near & ok])] = True
    allow = zf & np.isin(L, [mc.SKIN, mc.BLACK])
    s = pr.vfield(z["V"], z["f"], g - 0.5, allow)
    z, m, inf2 = mk.field_cut(z, m, s, allow, mc.BLACK, mc.SKIN, speck=0.01, name=f"lash {side}")
    info[f"lash_{side}"] = {k_: v for k_, v in inf2.items() if k_ != "region"}
op, nm = mk.topo_check(z["f"])
info.update(open=op, nonman=nm, faces=len(z["f"]))
print(json.dumps(info))
mc.save_m(who, tout, z, m)
json.dump(info, open(mc.CHK / f"m3_bride_{tout}.json", "w"), indent=1)
