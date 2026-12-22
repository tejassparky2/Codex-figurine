"""clay_fix: apply what scripts/clay_check.py finds (paint vs clay), labels only, mesh unchanged.
Same renders and masks as clay_check (its functions are imported; analyse() copied to also return the target colour):
  uncoloured (inside a raised blob, not its colour)        -> the blob's dominant colour (white/skin dots on beads)
  spill      (blob colour on flat clay in the ring round it) -> the ring's dominant colour (gold halo on the kurta)
  flatrelief (small flat patch of a relief-only colour)     -> the nearest other flat colour (gold patch on the collar)
Per face: pixel votes over all views; a face changes when >= --frac of its judged pixels vote for one target.
Off-crease edges are NOT changed here (they are smoothed by the contour split / reported).
usage: clay_fix.py in.npz out.npz [--box x0,x1,y0,y1,z0,z1] [--views ...] [--relief-labels 3] [--frac 0.5]
       [--keep-labels 1]  (labels never written over, e.g. glasses black)  [--json report.json]"""
import argparse, json, math, sys, time
from pathlib import Path
import numpy as np
import cv2
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT))
import clay_check as CC

def analyse_t(ids, P, cosv, F, L, d, a):
    ppm = a.ppm; ok = ids >= 0
    lab = np.where(ok, L[np.clip(ids, 0, None)], -1)
    H = np.where(ok, -(np.nan_to_num(P) @ d), np.nan)
    idx = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True)
    Hf = H[idx[0], idx[1]].astype(np.float32)
    sil = ndi.binary_dilation(CC.contours(ids, F), iterations=max(1, int(round(0.08 * ppm))))
    judged = ok & ~sil & (cosv >= math.cos(math.radians(a.max_slope)))
    Hs = cv2.GaussianBlur(Hf, (0, 0), max(0.5, 0.03 * ppm))
    base = cv2.morphologyEx(Hs, cv2.MORPH_OPEN, CC.disc(max(1, int(round(a.open * ppm)))))
    rel = Hs - base
    raised = ok & ~sil & (rel > a.t_up)
    tol = max(1, int(round(a.tol * ppm))); ring = max(tol + 1, int(round(a.ring * ppm)))
    tgt = np.full(ids.shape, -1, np.int64)
    comp, n = ndi.label(raised, structure=np.ones((3, 3)))
    nl = int(L.max()) + 2
    if n:
        cnt = np.bincount(comp.ravel(), minlength=n + 1)
        keep = cnt >= a.min_blob * ppm * ppm; keep[0] = False
        comp = np.where(keep[comp], comp, 0)
        m = comp > 0
        hist = np.bincount(comp[m] * nl + (lab[m] + 1), minlength=(n + 1) * nl).reshape(n + 1, nl)
        dom = hist.argmax(1) - 1; frac = hist.max(1) / np.maximum(hist.sum(1), 1)
        dist, (iy, ix) = ndi.distance_transform_edt(comp == 0, return_indices=True)
        near = comp[iy, ix]
        flat = ok & ~raised
        ringm = flat & (dist > tol) & (dist <= ring)
        rh = np.bincount(near[ringm] * nl + (lab[ringm] + 1), minlength=(n + 1) * nl).reshape(n + 1, nl)
        rdom = rh.argmax(1) - 1
        feat = (dom != rdom) & (frac >= 0.6) & (rh.sum(1) > 0) & keep
        inner = ndi.binary_erosion(comp > 0, CC.disc(tol)) & (comp > 0)
        unc = judged & inner & feat[comp] & (lab != dom[comp])
        spill = judged & ringm & feat[near] & (lab == dom[near])
        tgt[unc] = dom[comp][unc]; tgt[spill] = rdom[near][spill]
    for rl in a.relief_labels:
        rr = raised & (lab == rl)
        dr = ndi.distance_transform_edt(~rr) if rr.any() else np.full(ids.shape, 1e9)
        fl = ok & (lab == rl) & ~raised & (dr > ring)
        pc, pn = ndi.label(fl, structure=np.ones((3, 3)))
        if pn:
            sz = np.bincount(pc.ravel(), minlength=pn + 1) / ppm ** 2
            small = sz < a.flat_max; small[0] = False
            fl &= small[pc]
        fl &= judged
        if fl.any():
            other = ok & (lab != rl) & (lab >= 0)
            if other.any():
                _, (oy, ox) = ndi.distance_transform_edt(~other, return_indices=True)
                tgt[fl] = lab[oy, ox][fl]
    return tgt, judged

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("model"); ap.add_argument("out")
    ap.add_argument("--views", default="0,0;45,0;-45,0;90,0;-90,0;135,0;-135,0;180,0;0,35;0,-35;90,35;-90,35;180,35")
    ap.add_argument("--ppm", type=float, default=40); ap.add_argument("--tile", type=float, default=20)
    ap.add_argument("--open", type=float, default=0.7); ap.add_argument("--t-up", type=float, default=0.06)
    ap.add_argument("--tol", type=float, default=0.06); ap.add_argument("--ring", type=float, default=0.3)
    ap.add_argument("--max-slope", type=float, default=60.0); ap.add_argument("--min-blob", type=float, default=0.02)
    ap.add_argument("--relief-labels", default="3"); ap.add_argument("--flat-max", type=float, default=15.0)
    ap.add_argument("--box"); ap.add_argument("--frac", type=float, default=0.5)
    ap.add_argument("--keep-labels", default=""); ap.add_argument("--json")
    a = ap.parse_args()
    a.relief_labels = [int(x) for x in a.relief_labels.split(",") if x.strip()]
    keepl = [int(x) for x in a.keep_labels.split(",") if x.strip()]
    z = dict(np.load(a.model)); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    sel = np.ones(len(V), bool)
    if a.box:
        b = [float(x) for x in a.box.split(",")]
        sel = (V[:, 0] >= b[0]) & (V[:, 0] <= b[1]) & (V[:, 1] >= b[2]) & (V[:, 1] <= b[3]) & (V[:, 2] >= b[4]) & (V[:, 2] <= b[5])
    fsel = sel[F].all(1); Fd = F[fsel]; fmap = np.flatnonzero(fsel)
    hexes = CC.HEX
    model = CC.M.Model(V.astype(np.float32), Fd.astype(np.int32), L[fsel].astype(np.int16), hexes)
    R = CC.Renderer(model, hexes)
    ppm, tile = a.ppm, a.tile; W = int(round(tile * ppm))
    nl = int(L.max()) + 1
    votes = np.zeros((len(F), nl), np.int32); seen = np.zeros(len(F), np.int32)
    t0 = time.time()
    for vs in a.views.split(";"):
        yaw, elev = (float(x) for x in vs.split(","))
        d, s, u = CC.view_dir(yaw, elev)
        Vs = V[sel]; us, uu = Vs @ s, Vs @ u
        x0, x1, z0, z1 = us.min(), us.max(), uu.min(), uu.max()
        nx, nz = int(math.ceil((x1 - x0) / tile)), int(math.ceil((z1 - z0) / tile))
        cen_d = float((Vs @ d).mean())
        for iz in range(nz):
            for ix in range(nx):
                cx, cz = x0 + (ix + 0.5) * tile, z1 - (iz + 0.5) * tile
                if not ((us > cx - tile / 2) & (us < cx + tile / 2) & (uu > cz - tile / 2) & (uu < cz + tile / 2)).any():
                    continue
                c = s * cx + u * cz + d * cen_d
                cam = CC.ortho_cam(c, d, s, u, tile / 2, W)
                with R.ctx:
                    ids0 = np.asarray(R.ids(cam))
                ids = np.where(ids0 >= 0, fmap[np.clip(ids0, 0, None)], -1)
                if not (ids >= 0).any(): continue
                P, cosv = CC.hits(V, F, ids, cam)
                tgt, judged = analyse_t(ids, P, cosv, F, L, d, a)
                jm = judged & (ids >= 0)
                np.add.at(seen, ids[jm], 1)
                m = tgt >= 0
                if m.any():
                    np.add.at(votes, (ids[m], tgt[m]), 1)
        print(f"view {yaw:+.0f},{elev:+.0f} {time.time() - t0:.0f} s", flush=True)
    R.ctx.release()
    best = votes.argmax(1); bv = votes.max(1)
    chg = (bv > 0) & (bv >= a.frac * np.maximum(seen, 1)) & (best != L)
    for k in keepl:
        chg &= L != k
    L2 = L.copy(); L2[chg] = best[chg]
    c = V[F].mean(1); ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    pairs = {}
    for f_, t_ in zip(L[chg], best[chg]):
        pairs[f"{f_}->{t_}"] = pairs.get(f"{f_}->{t_}", 0) + 1
    print("changed faces", int(chg.sum()), "area %.2f mm2" % ar[chg].sum(), pairs)
    z["l"] = L2.astype(z["l"].dtype); np.savez(a.out, **z)
    if a.json:
        json.dump({"changed": int(chg.sum()), "area_mm2": float(ar[chg].sum()), "pairs": pairs,
                   "faces": np.flatnonzero(chg).tolist()}, open(a.json, "w"))
main()
