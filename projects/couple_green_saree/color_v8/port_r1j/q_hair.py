"""PORT q-round fault B (coordinator 14:25: "TEMPLE / SIDE HAIR PAINTED SKIN ... Paint ALL sculpted hair black ...
boundary on the crease where hair meets the smooth skin, 2D csmooth.  Both sides, down to the ear.  Do not paint black
onto smooth skin").  The k7 crease tool (r1j C5) with seeded markers instead of a band round the old line:
  side height map (hmap.Proj along the yaw-70 temple normal of q_seeds.py, 50 px/mm, half HALF);
  crease = Laplacian 0.04 mm, blur 1.5 px;  work region R = skin / black pixels within FAR mm of the black edge,
  not protected (eyes, brows), window |u| > UMIN, v < VMAX (bride frame);
  markers: outside R every pixel keeps its label; hair seeds (disk 0.25 mm, black) in the sculpted sideburn tongue;
  skin seeds on the ear, ear front, cheek, face; protected / other labels = barrier;
  watershed of the crease -> the hair basin stops on the crease ridges;  ADD ONLY (skin -> black);
  each added component is kept only if the crease along its new edge has median >= T_NEW (else flat skin: refused);
  a-mask smoothed (Gaussian SMOOTH mm) -> relief.paint conforming cut -> csmooth (sigma SIG, max dev 0.15 mm).
q3 (owner "Hair colors still uncolored"): QH_MASK=faces.npy (IN-mesh face mask, the hair_mass skin wedges of the
adopted ChatGPT check that have NO crease on their face side, so the watershed rule refuses them): the added region is
the mask's pixels (comps >= QH_MINA mm2), the new edge is a DESIGNED smooth line (union with the hair, Gaussian
QH_SMOOTH mm, add only, only within 0.3 mm of the mask), then the same conforming cut + csmooth.
usage: q_hair.py IN_TAG OUT_TAG seeds.json   (port_r1j/work/bride_<IN>.npz + _eye/_frame/_parent/_protect.npy)"""
import sys, json, os
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import j_common as jc
from j_common import r6, hmap, relief

IN, OUT, SJ = sys.argv[1:4]
P = jc.PPM
HALF = float(os.environ.get("QH_HALF", 8.0)); FAR = float(os.environ.get("QH_FAR", 3.5))
UMIN, VMAX = float(os.environ.get("QH_UMIN", 6.0)), float(os.environ.get("QH_VMAX", 3.0))
SMOOTH, SIG, T_NEW = float(os.environ.get("QH_SMOOTH", 0.10)), 0.35, 2.0
MINA = float(os.environ.get("QH_MINA", 0.3))
S = json.load(open(SJ))
A_, B_ = 1, 0


def fix_side(z, prot, side, sp, log, fmask=None):
    V, F, L = z["V"], z["f"], z["l"]
    cen = V[F].mean(1)
    o, eu, ev, en, _ = jc._frame("bride")
    at = np.asarray(sp["at"], float); nd = np.asarray(sp["n"], float)
    sel = r6.ball(V, F, at, HALF * 2.2, cen) & ~z["cap"].astype(bool)     # bride only: the groom head occludes her left temple
    pr = hmap.Proj(V, F, at, nd, ev, HALF, P, sel)
    ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0)
    Lim = np.where(ok, L[fid], -1); pim = ok & prot[fid]
    q = cen[fid] - o; uim, vim = q @ eu, q @ ev
    cr = hmap.crease(pr.H, P, 0.04)
    cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 10).astype(np.float32), (0, 0), 1.5)
    isA, isB = (Lim == A_) & ~pim, (Lim == B_) & ~pim
    bd = (isA & ndi.binary_dilation(isB)) | (isB & ndi.binary_dilation(isA))
    dB = ndi.distance_transform_edt(~bd) / P
    win = ok & (np.abs(uim) > UMIN) & (vim < VMAX)
    R = (isA | isB) & (dB < FAR) & win
    mk = np.zeros(Lim.shape, np.int32)
    mk[~R & isA] = 1; mk[~R & isB] = 2
    mk[~ok | (~isA & ~isB)] = 3
    yy, xx = np.mgrid[0:pr.W, 0:pr.W]
    seeds = {}
    for kind, lab in (("hair", 1), ("skin", 2)):
        X = np.asarray(sp[kind], float); px, py, _ = pr.pix(X)
        seeds[kind] = list(zip(px, py))
        for x0, y0 in zip(px, py):
            mk[((xx - x0) ** 2 + (yy - y0) ** 2 < (0.25 * P) ** 2) & R] = lab
    W = watershed(cr, mk)
    add = R & isB & (W == 1)
    # per added component: crease along its new edge (toward remaining skin)
    lb, nl = ndi.label(add)
    keep = np.zeros_like(add); comps = []
    for i in range(1, nl + 1):
        c = lb == i
        edge = c & ndi.binary_dilation(isB & ~add)
        a_mm2 = c.sum() / P ** 2
        med = float(np.median(cr[edge])) if edge.any() else 0.0
        on_seed = bool((c & (mk == 1) & R).any())     # only the basins of the hair seeds (the ear-back silhouette wedges
        good = a_mm2 >= 0.05 and med >= T_NEW and on_seed   # of the first run, crease 9.7, were not asked for)
        comps.append(dict(mm2=round(a_mm2, 3), crease_med=round(med, 2), seed=on_seed, kept=bool(good)))
        if good: keep |= c
    if fmask is not None:                        # q3 mask mode (see the docstring)
        mim = ok & fmask[fid] & R & isB
        mim = ndi.binary_closing(mim, iterations=int(0.06 * P)) & R & isB
        lb, nl = ndi.label(mim); keep = np.zeros_like(mim); comps = []
        for i in range(1, nl + 1):
            c = lb == i; a_mm2 = c.sum() / P ** 2
            edge = c & ndi.binary_dilation(isB & ~mim)
            comps.append(dict(mm2=round(a_mm2, 3), crease_med=round(float(np.median(cr[edge])), 2) if edge.any() else None,
                              kept=bool(a_mm2 >= MINA)))
            if a_mm2 >= MINA: keep |= c
        newA = isA | keep
        sm = ndi.gaussian_filter(newA.astype(np.float32), SMOOTH * P) > 0.5
        near = ndi.distance_transform_edt(~keep) / P < 0.3
        newA = isA | (R & sm & isB & near)
    else:
        newA = isA | keep
        sm = ndi.gaussian_filter(newA.astype(np.float32), SMOOTH * P) > 0.5
        newA = isA | (R & sm & (isA | isB))          # add only
    moved = newA & ~isA
    info = dict(name=side, added_px_mm2=round(float(moved.sum()) / P ** 2, 3), comps=sorted(comps, key=lambda d: -d["mm2"])[:8])
    nbd = moved & ndi.binary_dilation(isB & ~newA)
    info["crease_at_new_edge"] = round(float(np.median(cr[nbd])), 2) if nbd.any() else None
    d = dict(v=V, f=F, l=L, cap=z["cap"].astype(bool), src=z["par"], protect=(prot.astype(np.int8) * 4))
    Rf = np.zeros(len(F), bool); Rf[np.unique(pr.ids[ndi.binary_dilation(R, iterations=3) & ok])] = True
    may = Rf & np.isin(L, [A_, B_]) & ~prot & ~d["cap"]
    if moved.any():
        d2, added = relief.paint(d, pr, newA & (isA | isB | (Lim == A_)), 0.5, A_, B_, may, P, tol=0.12, log=log, deep=0.6)
    else:
        d2, added = d, 0
    V2, F2, L2 = d2["v"], d2["f"], d2["l"]
    info["faces_added"] = int(added)
    cen2 = V2[F2].mean(1); prot2 = (d2["protect"] & 4) > 0
    anchors = [np.asarray(x, float) for x in sp["hair"]]
    mayc = r6.ball(V2, F2, at, HALF, cen2) & np.isin(L2, [A_, B_]) & ~prot2
    d3, ci = jc.csmooth.smooth_line(dict(d2, protect=prot2), mayc, A_, B_, sigma=SIG, band=0.3, min_len=0.6,
                                    select=jc.csmooth.near_anchors(anchors, tol=3.0, min_len=0.6), fixed=prot2 | d2["cap"],
                                    name=side, log=log, max_dev=0.15, artefact=0.05)
    info["csmooth"] = {k_: v_ for k_, v_ in ci.items() if k_ != "chains"}
    z = dict(z); z.update(V=d3["v"], f=d3["f"], l=d3["l"], cap=d3["cap"], par=d3["src"])
    # picture: height | crease | before | after (+ seeds)
    after = newA
    col = lambda M_: np.where(M_[..., None], np.array([40, 40, 40], np.uint8), np.array([168, 186, 230], np.uint8))
    im = [hmap.vis(pr.H), hmap.vis(cr, 0, 4), col(isA | (Lim == A_)), col(after | (Lim == A_))]
    for x in im:
        hmap.contour(x, R, (0, 200, 0)); hmap.contour(x, isA, (255, 0, 255)); hmap.contour(x, moved, (0, 0, 255))
        for kind, cc in (("hair", (0, 0, 255)), ("skin", (0, 200, 0))):
            for x0, y0 in seeds[kind]:
                cv2.circle(x, (int(x0), int(y0)), 5, cc, -1)
    cv2.imwrite(str(jc.V8 / "work" / "port" / f"q_hair_{side}.png"),
                np.concatenate([np.concatenate(im[:2], 1), np.concatenate(im[2:], 1)], 0))
    log(f"  {side}: {json.dumps(info)}")
    return z, info


if __name__ == "__main__":
    who = "bride"
    z, m = jc.load_j(who, IN)
    par = np.load(jc.WORK / f"{who}_{IN}_parent.npy")
    prot = np.load(jc.WORK / f"{who}_{IN}_protect.npy").astype(bool)
    z["par"] = np.arange(len(z["f"]), dtype=np.int64)
    rep = []
    fm0 = np.load(os.environ["QH_MASK"]).astype(bool) if os.environ.get("QH_MASK") else None
    for side in os.environ.get("QH_SIDES", "l r").split():
        z, info = fix_side(z, prot[z["par"]], side, S[side], print,
                           None if fm0 is None else fm0[z["par"]]); rep.append(info)
    qq = z.pop("par")
    z["src"] = np.asarray(z["src"])[qq]
    jc.save_j(who, OUT, z, {"eye": m["eye"][qq], "frame": m["frame"][qq]},
              extra={"parent": par[qq], "parent_prev": qq, "protect": prot[qq]})
    print(who, "edges", r6.edge_stats(z["f"]), flush=True)
    json.dump(rep, open(jc.CHK / f"q_hair_{OUT}.json", "w"), indent=1)
