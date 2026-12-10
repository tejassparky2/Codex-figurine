"""A8 step 2 (circles 2, 3): the lid-margin ridge on the INNER side of each eye = the band from the eyeball wall (the
0.5 mm step up from the eyeball) out to the groove where the face slope starts (black-hat of h, R 0.35 > GRV), on rays
from the iris centre; rays with no groove within MAXW get nothing (the ridge fades).  Band components touching the
current liner -> black (skin and the white sliver that sits ON the ridge; the eyeball itself is not touched).  One cut.
usage (cwd work/): IN=a6/figure_a8_obj.npz OUT=figure_a8.npz a8_lid.py"""
import sys, json, os, time
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap, ffcam
from pipeline import conforming_cut as CC
from PIL import Image
E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
t0 = time.time(); SK, BK, WH = 0, 1, 2; INFO = json.load(open("a8_objects.json"))
GRV, MAXW, TOL = E("GRV", "0.006"), E("MAXW", "1.0"), E("TOL", "0.8")
z = np.load(os.environ.get("IN", "a6/figure_a8_obj.npz"))
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]; dbg = []
for nm, e in EJ.items():
    out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"], float); Ri = float(e["iris_r"])
    ctr = (ic[0] - out * 2.5, ic[1]); half = 3.5; PPM = 80
    rl = V[F].mean(1) - o; A_, B_, H_ = rl @ eu, rl @ ev, rl @ en
    keep = (np.abs(A_ - ctr[0]) < half + 1.5) & (np.abs(B_ - ctr[1]) < half + 1.5) & (H_ > -8)
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); fid = g["fid"]; hit = fid >= 0; W = g["W"]
    h = np.where(hit, g["h"], np.nanmin(np.where(hit, g["h"], np.nan))); LB = np.where(hit, lb[np.clip(fid, 0, None)], -1)
    jj, ii = np.meshgrid(np.arange(W), np.arange(W)); AA = ctr[0] - half + (jj + 0.5) / PPM; BB = ctr[1] + half - (ii + 0.5) / PPM
    gy, gx = np.gradient(h, 1.0 / PPM); grad = np.hypot(gx, gy)
    # geometric eyeball: low-slope region containing the iris centre, bounded by the wall (slope > 2.5)
    rr0 = np.hypot(AA - ic[0], BB - ic[1]); lab, _ = ndi.label((grad < 2.5) & np.isin(LB, [WH, BK]) & (rr0 < Ri + 2.2)); ci, cj = int(round((ctr[1] + half - ic[1]) * PPM)), int(round((ic[0] - ctr[0] + half) * PPM))
    ci = np.clip(ci, 0, W - 1); cj = np.clip(cj, 0, W - 1)
    EBg = ndi.binary_fill_holes(lab == lab[ci, cj]) if lab[ci, cj] > 0 else np.zeros_like(hit)
    EBg = ndi.binary_dilation(EBg, iterations=1) | ((LB == BK) & (np.hypot(AA - ic[0], BB - ic[1]) < Ri + 0.05))
    rq = max(int(0.35 * PPM), 1); yy, xx = np.mgrid[-rq:rq + 1, -rq:rq + 1]
    bh = ndi.grey_closing(h, footprint=xx ** 2 + yy ** 2 <= rq * rq) - h
    groove = bh > GRV
    # rays from the iris centre over the inner half
    band = np.zeros_like(hit); nray = 0; nhit = 0
    dEB = ndi.distance_transform_edt(~EBg) / PPM
    for ang in np.linspace(-np.pi / 2 - 0.3, np.pi / 2 + 0.6, 900):
        d = np.array([np.cos(ang) * -out, np.sin(ang)])        # inner side = -out
        nray += 1; t = np.arange(Ri - 0.5, Ri + 4.0, 0.5 / PPM)
        pa, pb = ic[0] + t * d[0], ic[1] + t * d[1]
        jx = np.round((pa - ctr[0] + half) * PPM - 0.5).astype(int); iy = np.round((ctr[1] + half - pb) * PPM - 0.5).astype(int)
        ok = (jx >= 0) & (jx < W) & (iy >= 0) & (iy < W)
        if not ok.all():
            jx, iy, t = jx[ok], iy[ok], t[ok]
        if len(t) == 0:
            continue
        outEB = ~EBg[iy, jx]
        k0 = np.flatnonzero(outEB & (np.cumsum(~outEB[::-1])[::-1] == 0))   # first sample after the last eyeball sample
        if len(k0) == 0:
            continue
        k0 = k0[0]; seg = np.arange(k0, len(t)); seg = seg[(t[seg] - t[k0]) <= MAXW]
        gz = np.flatnonzero(groove[iy[seg], jx[seg]] & ((t[seg] - t[k0]) > 0.15))
        if len(gz) == 0:
            continue
        nhit += 1; sl = seg[:gz[0]]
        band[iy[sl], jx[sl]] = True
    band = ndi.binary_closing(band, iterations=2) & ~EBg & hit
    band &= (BB > ic[1] - 2.6)
    # keep band components touching the current liner black
    lab2, n2 = ndi.label(band); tch = np.unique(lab2[ndi.binary_dilation(LB == BK, iterations=2) & band & ~((np.hypot(AA - ic[0], BB - ic[1]) < Ri + 0.1))])
    band = np.isin(lab2, tch[tch > 0])
    S = ndi.gaussian_filter((ndi.distance_transform_edt(~band) - ndi.distance_transform_edt(band)) / PPM, 0.04 * PPM)
    cam = ffcam.cam(o, eu, ev, en, ctr, half, W, fov_deg=1.0); gg = dict(cam=cam)
    hfi = np.where(hit, h, -99.0); allow = ndi.binary_dilation(band, iterations=int(0.3 * PPM)) & ~EBg
    allowf = allow.astype(np.float32)
    def vis(P):
        return ((P - o) @ en > hmap.sample(hfi, gg, P, -99.0) - TOL) & (hmap.sample(allowf, gg, P, 0.0) > 0.5)
    vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S, gg, V[vm], 9.0)
    nf0 = len(F)
    V, F, arrs, ncut = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
    vm = vis(V); s_ = np.full(len(V), 9.0); s_[vm] = hmap.sample(S, gg, V[vm], 9.0); fS = s_[F].mean(1); fz = vm[F].all(1)
    ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    cF = V[F].mean(1); rrF = np.hypot((cF - o) @ eu - ic[0], (cF - o) @ ev - ic[1])
    pt = fz & (fS < 0) & np.isin(lb, [SK, WH]) & (rrF > Ri + 0.1)
    INFO[nm]["lid_ridge_inner_skin_to_black_mm2"] = round(float(ar[pt & (lb == SK)].sum()), 3)
    INFO[nm]["lid_ridge_inner_white_to_black_mm2"] = round(float(ar[pt & (lb == WH)].sum()), 3)
    INFO[nm]["lid_rays_with_ridge"] = f"{nhit}/{nray}"
    lb[pt] = BK; PROT[pt] = True
    print(nm, {k: v for k, v in INFO[nm].items() if k.startswith("lid")}, f"{time.time()-t0:.0f}s", flush=True)
    im = np.zeros((W, W, 3), np.uint8); im[..., :] = (np.clip((h - np.percentile(h, 2)) / 3, 0, 1) * 200)[..., None]
    im[EBg] = im[EBg] // 2 + np.array([0, 0, 120], np.uint8); im[groove] = [0, 255, 0]; im[band] = [255, 0, 0]
    dbg.append(Image.fromarray(im))
Image.fromarray(np.hstack([np.asarray(d) for d in dbg])).save("a6/a8_dbg_lid.png")
np.savez(os.environ.get("OUT", "figure_a8.npz"), v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB,
         parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
Ed = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(Ed, axis=0, return_counts=True)
INFO["edges_not2"] = int((cnt != 2).sum()); INFO["faces"] = int(len(F))
json.dump(INFO, open("a8_objects.json", "w"), indent=1); print(INFO["edges_not2"], INFO["faces"], f"{time.time()-t0:.0f}s")
