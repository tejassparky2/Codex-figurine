"""Brows traced to the sculpt: the raised plateau above a thin-plate base surface, outline snapped to the concave
crease at its foot (watershed between a core marker and an outside marker), then cut into the mesh (hmap.Proj.apply).
Rule (family r14): a brow covers its WHOLE sculpted plateau; a brow painted flat above the sculpt leaves a skin rim.
usage: s_brows.py in_dir out_dir [names]   (writes report/brows_<name>.jpg debug maps)"""
import sys, json
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import r6, hmap

PPM = 50
# name: part, centre (on the brow), seed ball radius, half view, hair guard: black pixels higher than the brow top by
# more than this (mm) are hair and never change
BROWS = {
    "bride_R": ("bride", (-8.4, -18.1, 99.5), 4.0, 6.0),
    "bride_L": ("bride", (0.8, -15.1, 99.0), 4.0, 6.0),
    "groom_R": ("groom", (16.7, -12.9, 106.3), 4.5, 6.5),
    "groom_L": ("groom", (30.6, -17.5, 109.1), 4.5, 6.5),
}


def trace(pr, Lim, near_img, prot_img, name, dbg):
    H = pr.H
    seed0 = (Lim == r6.BLACK) & near_img & ~prot_img
    # the brow component of the seed (largest), not the hair lock: hair stands far above the brow plateau
    Mk = ndi.binary_dilation(seed0, iterations=int(1.0 * PPM)) & np.isfinite(H) & ~prot_img
    blk = ndi.binary_dilation((Lim == r6.BLACK) & np.isfinite(H), iterations=int(0.3 * PPM))
    base = hmap.biharm(H, (Mk | blk) & np.isfinite(H)); rel = H - base
    core = ndi.binary_erosion(seed0, iterations=int(0.25 * PPM))
    pl = np.nanpercentile(rel[core], 60) if core.sum() > 50 else 0.5
    hair = (Lim == r6.BLACK) & (rel > pl + 0.5)
    hair = ndi.binary_dilation(hair, iterations=int(0.3 * PPM)) & (Lim == r6.BLACK)
    cand = (rel > max(0.08, 0.25 * pl)) & Mk & ~hair
    lb, k = ndi.label(cand)
    ov = ndi.sum(seed0, lb, range(1, k + 1)) if k else np.zeros(0)
    B0 = (lb == 1 + int(np.argmax(ov))) if k else seed0
    # watershed on the foot crease between the core and the outside
    cr = hmap.crease(H, PPM, 0.04); cr = cv2.GaussianBlur(np.clip(cr, 0, 10), (0, 0), 1.0)
    mk = np.zeros(H.shape, np.int32)
    mk[~ndi.binary_dilation(B0, iterations=int(0.45 * PPM)) | prot_img | ~np.isfinite(H)] = 1
    inner = ndi.binary_erosion(B0, iterations=int(0.25 * PPM))
    mk[inner] = 2
    B = watershed(cr, mk) == 2
    B = ndi.binary_opening(B, iterations=int(0.1 * PPM)); B = ndi.binary_fill_holes(B)
    lb, k = ndi.label(B); B = lb == 1 + int(np.argmax(ndi.sum(B, lb, range(1, k + 1))))
    B = ndi.gaussian_filter(B.astype(np.float32), 0.06 * PPM) > 0.5
    if dbg is not None:
        a = hmap.vis(H); b = hmap.vis(rel, -0.1, max(pl, 0.3) * 1.3); e = hmap.vis(cr, 0, 4)
        for im in (a, b, e):
            hmap.contour(im, seed0, (255, 120, 0)); hmap.contour(im, B, (0, 0, 255)); hmap.contour(im, hair, (0, 200, 0))
        cv2.imwrite(dbg, np.concatenate([a, b, e], 1))
    ys, xs = np.nonzero(B)
    info = dict(plateau_mm=round(float(pl), 3), area_mm2=round(float(B.sum()) / PPM ** 2, 2),
                old_area_mm2=round(float(seed0.sum()) / PPM ** 2, 2),
                thickness_mm=round(2 * float(ndi.distance_transform_edt(B).max()) / PPM, 2))
    return B, Mk, hair, seed0, info


def run(d, name, spec, dbg=None, log=print):
    part, c, rb, half = spec
    V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1); N, ar = r6.normals(V, F)
    near = r6.ball(V, F, c, rb, cen) & (L == r6.BLACK)
    n = (N[near] * ar[near, None]).sum(0); n /= np.linalg.norm(n)
    sel = r6.ball(V, F, c, half * 2.2, cen)
    pr = hmap.Proj(V, F, c, n, [0, 0, 1], half, PPM, sel)
    ids = pr.ids; ok = ids >= 0; fid = np.maximum(ids, 0)
    Lim = np.where(ok, L[fid], -1)
    fixed = r6.design_fixed(V, F, d["protect"], 0.4, cen)
    near_img = ok & near[fid]; prot_img = ok & fixed[fid]
    B, Mk, hair, seed0, info = trace(pr, Lim, near_img, prot_img, name, dbg)
    # brow outline as a signed distance (mm, < 0 inside); faces in the zone (Mk) that are skin or seed black change
    sdf = hmap.sdf_of(B, PPM, 1.0)
    zone_img = ndi.binary_dilation(B, iterations=int(0.8 * PPM)) & ok & ~hair & ~prot_img
    # faces by where their centroid projects (also the steep side walls the map does not see), facing the view
    px, py, _ = pr.pix(cen); inb = (px >= 0) & (py >= 0) & (px < pr.W - 1) & (py < pr.W - 1)
    zone_f = np.zeros(len(F), bool); q = np.flatnonzero(inb & sel)
    zone_f[q] = zone_img[np.round(py[q]).astype(int), np.round(px[q]).astype(int)]
    zone_f &= (N @ n) > 0.0
    allow = sel & ~fixed & ~d["cap"] & np.isin(L, [r6.SKIN, r6.BLACK]) & zone_f
    hair_f = np.zeros(len(F), bool); hair_f[np.unique(ids[hair & ok])] = True
    allow &= ~hair_f
    nf0 = len(F)
    V2, F2, arrs, inside, valid = pr.apply(V, F, sdf, [L, d["cap"], d["src"], d["protect"], zone_f, near, fixed], allow, tol=1e9)
    L2, cap2, src2, prot2, zone2, near2, fixed2 = arrs
    L2 = L2.copy()
    L2[inside & zone2] = r6.BLACK
    L2[valid & ~inside & zone2 & (L2 == r6.BLACK)] = r6.SKIN
    reg = r6.ball(V2, F2, c, rb + 1.0) & np.isin(L2, [r6.SKIN, r6.BLACK])
    L2 = r6.clean_specks(V2, F2, L2, reg, [r6.SKIN, r6.BLACK], 0.3, keep=fixed2, log=log)
    info["faces_added"] = len(F2) - nf0
    log(f"  {name}: {info}")
    d = dict(d); d.update(v=V2, f=F2, l=L2, cap=cap2, src=src2, protect=prot2)
    return d, info


if __name__ == "__main__":
    a = sys.argv; ind, outd = Path(a[1]), Path(a[2]); outd.mkdir(parents=True, exist_ok=True)
    names = a[3].split(",") if len(a) > 3 else list(BROWS)
    rep = {}
    for part in ("bride", "groom"):
        d = r6.load(ind / f"{part}.npz")
        for nm in names:
            if BROWS[nm][0] != part: continue
            d, rep[nm] = run(d, nm, BROWS[nm], str(r6.H / "report" / f"brows_{nm}.jpg"))
        print(part, "edges", r6.edge_stats(d["f"]))
        r6.save(outd / f"{part}.npz", d)
    json.dump(rep, open(outd / "brows.json", "w"), indent=1)
