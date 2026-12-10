"""A7 brows (owner circles a, f on A6): brow WHITE = the clay brow pad exactly (relief = h - grey_opening(h, 1.5 mm)
> 0.05 within 0.25 mm of the > 0.15 core; the pad = the relief component with most white, not touching the window
border).  Within 1.0 mm of the pad (hair excluded via the A4 hair mask) white <-> skin only; refine + conforming cut on
the pad SDF (gaussian 0.05 mm).  usage (cwd work/): IN=figure_a7.npz OUT=figure_a7b.npz a7_brows.py (after a7_brow_probe.py)"""
import sys, json, os, time
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap, ffcam, decal_refine
from pipeline import conforming_cut as CC
from PIL import Image
E = lambda k, d: float(os.environ.get(k, d))
t0 = time.time(); SK, WH = 0, 2; INFO = {}
z = np.load(os.environ.get("IN", "figure_a7.npz"))
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
# hair faces of figure_a4 (a4_hairmask) -> 3D points
for nm in ("brow_L", "brow_R"):
    # fresh height map on the CURRENT mesh (the previous brow's refine/cut renumbers faces)
    g0 = np.load(f"a6/{nm}_hm.npz"); ctr = g0["ctr"]; half = float(g0["half"]); PPM = int(g0["ppm"])
    cc = V[F].mean(1); rl = cc - o; A_, B_, H_ = rl @ eu, rl @ ev, rl @ en
    keep = (np.abs(A_ - ctr[0]) < half + 1) & (np.abs(B_ - ctr[1]) < half + 1) & (H_ > -8)
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=tuple(ctr), half=half, ppm=PPM)
    fid = g["fid"]; hit = fid >= 0; Wg = g["W"]
    hf_ = np.where(hit, g["h"], np.nanmin(np.where(hit, g["h"], np.nan))); Rr = E("R", "1.5")
    s3 = 3; rs = max(int(Rr * PPM / s3), 1); yy3, xx3 = np.mgrid[-rs:rs + 1, -rs:rs + 1]
    th = hf_ - ndi.zoom(ndi.grey_opening(hf_[::s3, ::s3], footprint=xx3 ** 2 + yy3 ** 2 <= rs * rs), s3, order=1)[:Wg, :Wg]
    W = th.shape[0]; P = g["P"]
    disk = lambda r: (lambda q: (np.mgrid[-q:q + 1, -q:q + 1] ** 2).sum(0) <= q * q)(max(int(round(r * PPM)), 1))
    sdf = lambda m: (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM
    LB = np.where(hit, lb[np.clip(fid, 0, None)], -1)
    hh = np.where(hit, g["h"], np.nan); hfill = np.where(hit, hh, np.nanmin(hh))
    gy_, gx_ = np.gradient(hfill, 1.0 / PPM); slope = np.hypot(gx_, gy_)
    # pad = relief core > 0.15 mm, edge at the foot (relief 0.05 within 0.25 mm of the core): includes the pad walls.
    # (the white_tee_jeans precedent numbers r 2 mm / > 0.30 mm + slope rim were tried first: on this sculpt they
    #  selected the hair, not the brow pad -> logged as failed)
    core = ndi.binary_opening((th > 0.15) & hit, disk(0.05))
    RMb = (th > 0.05) & (ndi.distance_transform_edt(~core) / PPM <= 0.25) & hit
    lab, n = ndi.label(RMb); bd = np.zeros_like(RMb); bd[:2] = bd[-2:] = bd[:, :2] = bd[:, -2:] = True
    badc = set(np.unique(lab[bd]).tolist())
    best, bw = 0, 0
    xx_ = np.arange(W)[None, :] * np.ones((W, 1), int)
    inner = (xx_ > 0.45 * W) if nm == "brow_L" else (xx_ < 0.55 * W)     # circles (a), (f): the INNER ends
    for ci in range(1, n + 1):
        m = lab == ci; wcount = (m & (LB == WH) & inner).sum()
        if wcount > bw:
            best, bw = ci, wcount
    pad = lab == best
    _h = ndi.binary_fill_holes(pad) & ~pad; _hl, _hn = ndi.label(_h)
    if _hn:
        _hs = ndi.sum(_h, _hl, range(1, _hn + 1)) / PPM ** 2; pad |= np.isin(_hl, 1 + np.flatnonzero(_hs < 0.5))
    # hair pixels: nearest A4 hair face within 0.08 mm
    # hair = everything ABOVE the pad in its columns (the A4 hair mask also holds the brows, so it cannot be used)
    rows = np.arange(W)[:, None] * np.ones((1, W), int); top = np.where(pad.any(0), np.argmax(pad, 0), 0)
    hairpx = hit & (rows < top[None, :]) & ~pad
    zone = ndi.binary_dilation(pad, disk(1.6)) & hit & ~hairpx & inner
    S = ndi.gaussian_filter(sdf(pad), 0.05 * PPM)
    INFO[nm] = dict(pad_inner_mm2=round(float((pad & inner).sum() / PPM ** 2), 2), white_outside_pad_px_mm2=round(float((zone & (LB == WH) & (S >= 0)).sum() / PPM ** 2), 3),
                    skin_inside_pad_px_mm2=round(float((zone & (LB == SK) & (S < 0)).sum() / PPM ** 2), 3), hair_px_in_zone_mm2=round(float((ndi.binary_dilation(pad, disk(1.0)) & hairpx & ~pad).sum() / PPM ** 2), 3))
    img = np.stack([np.clip(0.5 + th, 0, 1) * 255] * 3, -1).astype(np.uint8)
    img[LB == WH] = (img[LB == WH] * 0.6 + np.array([0, 0, 100])).astype(np.uint8)
    for m_, col in ((pad, (255, 0, 0)), (zone, (0, 200, 0)), (hairpx, (255, 160, 0))):
        img[m_ ^ ndi.binary_erosion(m_)] = col
    Image.fromarray(img).save(f"renders/a7_dbg_{nm}.png")
    print(nm, INFO[nm], flush=True)
    if os.environ.get("STAGE", "apply") == "design":
        continue
    cam = ffcam.cam(o, eu, ev, en, tuple(ctr), half, W, fov_deg=1.0); gg = dict(cam=cam)
    hfi = np.where(hit, g["h"], -99.0); allow = ndi.gaussian_filter(zone.astype(np.float32), 1.0)
    def vis(Pp):
        return ((Pp - o) @ en > hmap.sample(hfi, gg, Pp, -99.0) - 0.6) & (hmap.sample(allow, gg, Pp, 0.0) > 0.5)
    for lev in range(2):
        cF0 = V[F].mean(1); ed = np.linalg.norm(V[F] - V[np.roll(F, 1, 1)], axis=2).max(1)
        sel = vis(cF0) & (np.abs(hmap.sample(S, gg, cF0, 9.0)) < np.maximum(0.15, ed)) & (ed > 0.04)
        if not sel.any():
            break
        V, F, idx, _ = decal_refine.refine(V, F, np.arange(len(F)), np.zeros(len(F), np.int64), sel)
        lb, RGB, PAR, KIND, PROT = lb[idx], RGB[idx], PAR[idx], KIND[idx], PROT[idx]
    vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S, gg, V[vm], 9.0)
    V, F, arrs, ncut = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
    vm = vis(V); s_ = np.full(len(V), 9.0); s_[vm] = hmap.sample(S, gg, V[vm], 9.0); fS = s_[F].mean(1); fz = vm[F].all(1)
    ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    ws = fz & (fS >= 0) & (lb == WH); sw = fz & (fS < 0) & (lb == SK)
    lb[ws] = SK; lb[sw] = WH; PROT[ws | sw] = True
    INFO[nm].update(mesh_white_to_skin_mm2=round(float(ar[ws].sum()), 3), mesh_skin_to_white_mm2=round(float(ar[sw].sum()), 3))
    print(nm, "mesh", INFO[nm], f"{time.time()-t0:.0f}s", flush=True)
if os.environ.get("STAGE", "apply") != "design":
    # white specks < 0.05 mm2 left near the brows (hidden-face leftovers) -> skin
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    cF = V[F].mean(1); rel = cF - o; near = (rel @ ev > 4.0) & (rel @ ev < 11.5) & (np.abs(rel @ eu) < 12) & (rel @ en > -6)
    ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    Ed = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; fi = np.tile(np.arange(len(F)), 3); Ed.sort(1)
    key = Ed[:, 0] * len(V) + Ed[:, 1]; oo = np.argsort(key); k_ = key[oo]; f_ = fi[oo]; sm = k_[1:] == k_[:-1]
    a_, b_ = f_[:-1][sm], f_[1:][sm]; ok = lb[a_] == lb[b_]
    _, cl = connected_components(coo_matrix((np.ones(ok.sum()), (a_[ok], b_[ok])), shape=(len(F), len(F))), directed=False)
    car = np.bincount(cl, ar); cnear = np.bincount(cl, near.astype(float)) > 0
    sp = 0.0
    for ci in np.flatnonzero(cnear & (car < 0.05)):
        fs = np.flatnonzero(cl == ci)
        if lb[fs[0]] == WH and near[fs].all():
            lb[fs] = SK; sp += car[ci]
    INFO["white_specks_to_skin_mm2"] = round(float(sp), 4)
    np.savez(os.environ.get("OUT", "figure_a7b.npz"), v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB,
             parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
    Ed = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(Ed, axis=0, return_counts=True)
    INFO["edges_not2"] = int((cnt != 2).sum()); INFO["faces"] = int(len(F))
json.dump(INFO, open("a7_brows.json", "w"), indent=1); print(INFO.get("edges_not2"), INFO.get("faces"))
