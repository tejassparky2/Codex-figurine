"""(e) Brows on their sculpted plateaus (B2 + the other three brows).
Rule (family r14): a brow covers its WHOLE sculpted plateau; a brow painted flat above the sculpt leaves a skin rim.
  trace: the raised plateau above a thin-plate (biharmonic) base surface, the piece that holds the old brow paint,
         outline snapped to the concave crease at its foot (watershed core / outside), smoothed;
  cut:   relief.paint_h (the foot ring follows the sculpt on the steep brow walls, not the projected outline), the old
         brow paint outside the plateau goes back to skin.  Hair (black standing far above the brow plateau, or black
         not connected to the brow paint) and the eye design (protect + 0.4 mm) never change.
usage: s_brows2.py in_dir out_dir [names]   (debug maps work/brow2_<name>.jpg)"""
import sys, json
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import r6, hmap, relief

PPM = 50
# name: part, centre (on the brow), seed ball radius, half view
BROWS = {
    "bride_R": ("bride", (-8.4, -18.1, 99.5), 4.0, 6.0),
    "bride_L": ("bride", (0.8, -15.1, 99.0), 4.0, 6.0),
    "groom_R": ("groom", (16.7, -12.9, 106.3), 4.5, 6.5),
    "groom_L": ("groom", (30.6, -17.5, 109.1), 4.5, 6.5),
}
SMOOTH = 0.06          # mm blur of the traced outline
RING_THR = 1.0         # crease mask level for the foot ring (0.7 and 1.5 gave the same outlines)
T0_FRAC = 0.12         # a vertex counts as brow above T0_FRAC x plateau height (min 0.05 mm): the walls down to the foot
M_OUT, M_IN = 0.03, 0.25  # deeper than m_in inside the ring = black whatever the height (a dip at the bride's inner tip
                          # left a skin bite with height-only); nearer the ring the height decides (the forehead under the
                          # groom's brow ledge stays skin)
OUTER_MM = 0.5         # outside marker = beyond the inner marker + this


def trace(pr, Lim, near_img, prot_img, dbg):
    H = pr.H
    seed0 = (Lim == r6.BLACK) & near_img & ~prot_img
    Mk = ndi.binary_dilation(seed0, iterations=int(1.0 * PPM)) & np.isfinite(H) & ~prot_img
    blk = ndi.binary_dilation((Lim == r6.BLACK) & np.isfinite(H), iterations=int(0.3 * PPM))
    base = hmap.biharm(H, (Mk | blk) & np.isfinite(H)); rel = H - base
    core = ndi.binary_erosion(seed0, iterations=int(0.25 * PPM))
    pl = float(np.nanpercentile(rel[core], 60)) if core.sum() > 50 else 0.5
    hair = (Lim == r6.BLACK) & (rel > pl + 0.5)
    hair = ndi.binary_dilation(hair, iterations=int(0.3 * PPM)) & (Lim == r6.BLACK)
    cr = hmap.crease(H, PPM, 0.04); cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 10).astype(np.float32), (0, 0), 1.5)
    # 1) the foot crease ring: a brow is a raised pad whose foot is a closed concave ring; the sculpted hair grooves
    #    inside it split the pad into strips = holes of the crease mask.  Strips that hold the old paint -> markers.
    R = cr > RING_THR
    holes = ndi.binary_fill_holes(R) & ~R
    lb, k = ndi.label(holes)
    sd = ndi.binary_dilation(seed0, iterations=int(0.3 * PPM))
    area = ndi.sum(np.ones_like(holes), lb, range(1, k + 1)); ov = ndi.sum(sd, lb, range(1, k + 1))
    bad = ndi.sum(prot_img | hair, lb, range(1, k + 1))
    keep = 1 + np.flatnonzero((area < 15 * PPM ** 2) & (ov > 0.3 * area) & (area > 4) & (bad < 0.2 * area))
    S = np.isin(lb, keep)
    method = "ring"
    if S.sum() < 0.4 * seed0.sum():
        # 2) fallback: the raised plateau above the base, the piece that holds the old paint
        method = "relief"
        cand = (rel > max(0.06, 0.15 * pl)) & Mk & ~hair
        lb, k = ndi.label(cand)
        ov = ndi.sum(seed0, lb, range(1, k + 1)) if k else np.zeros(0)
        B0 = (lb == 1 + int(np.argmax(ov))) if k else seed0
        S = ndi.binary_erosion(B0, iterations=int(0.25 * PPM))
    mk = np.zeros(H.shape, np.int32)
    mk[~ndi.binary_dilation(S, iterations=int(OUTER_MM * PPM)) | prot_img | ~np.isfinite(H) | hair] = 1
    mk[S] = 2
    B = watershed(cr, mk) == 2
    B = ndi.binary_fill_holes(B)
    lb, k = ndi.label(B); B = lb == 1 + int(np.argmax(ndi.sum(B, lb, range(1, k + 1))))
    B = (ndi.gaussian_filter(B.astype(np.float32), SMOOTH * PPM) > 0.5) & ~prot_img
    if dbg is not None:
        a = hmap.vis(H); b = hmap.vis(rel, -0.1, max(pl, 0.3) * 1.3); e = hmap.vis(cr, 0, 4)
        for im in (a, b, e):
            hmap.contour(im, seed0, (255, 120, 0)); hmap.contour(im, B, (0, 0, 255)); hmap.contour(im, hair, (0, 200, 0))
        cv2.imwrite(dbg, np.concatenate([a, b, e], 1))
    info = dict(method=method, plateau_mm=round(pl, 3), area_mm2=round(float(B.sum()) / PPM ** 2, 2),
                old_area_mm2=round(float(seed0.sum()) / PPM ** 2, 2))
    return B, base, hair, pl, info


def run(d, name, spec, dbg=None, log=print):
    part, c, rb, half = spec
    V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1); N, ar = r6.normals(V, F)
    sel = r6.ball(V, F, c, half * 2.2, cen)
    fixed = r6.design_fixed(V, F, d["protect"], 0.4, cen)
    near = r6.ball(V, F, c, rb, cen) & (L == r6.BLACK) & ~fixed
    n = (N[near] * ar[near, None]).sum(0); n /= np.linalg.norm(n)
    pr = hmap.Proj(V, F, c, n, [0, 0, 1], half, PPM, sel)
    ids = pr.ids; ok = ids >= 0; fid = np.maximum(ids, 0)
    Lim = np.where(ok, L[fid], -1)
    near_img = ok & near[fid]; prot_img = ok & fixed[fid]
    B, base, hair, pl, info = trace(pr, Lim, near_img, prot_img, dbg)
    # the old brow paint (may go back to skin): black faces near the plateau that are not hair (the brows touch the
    # hair mass through the temples: a component test takes the hair too) -- by height above the base and the hair map
    zone = ndi.binary_dilation(B | near_img, iterations=int(0.6 * PPM)) & ~ndi.binary_dilation(hair, iterations=2)
    Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 5)
    bf = np.flatnonzero(sel & (L == r6.BLACK) & ~fixed)
    px, py, z = pr.pix(cen[bf]); inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
    bf, px, py, z = bf[inb], px[inb], py[inb], z[inb]
    zn = ndi.map_coordinates(zone.astype(np.float32), [py, px], order=0) > 0.5
    relf = (cen[bf] - pr.c) @ pr.n - ndi.map_coordinates(relief.fill_nan(base), [py, px], order=1)
    dz = z - ndi.map_coordinates(Dmin, [py, px], order=0)
    old = np.zeros(len(F), bool); old[bf[zn & (relf < pl + 0.4) & (dz < 0.8)]] = True
    may = sel & ~fixed & ~d["cap"] & ((L == r6.SKIN) | old)
    t0 = max(0.05, T0_FRAC * pl)
    d, added = relief.paint_h(d, pr, B, base, r6.BLACK, r6.SKIN, may, PPM, t0=t0, m_out=M_OUT, m_in=M_IN,
                              ring_mm=0.5, deep=0.8, out_faces=old, log=log)
    V, F, L = d["v"], d["f"], d["l"]
    reg = r6.ball(V, F, c, rb + 1.0) & np.isin(L, [r6.SKIN, r6.BLACK])
    fixed2 = r6.design_fixed(V, F, d["protect"], 0.4)
    L2 = r6.clean_specks(V, F, L, reg, [r6.SKIN, r6.BLACK], 0.3, keep=fixed2, log=log)
    info.update(t0=round(t0, 3), faces_added=added, speck_faces=int((L2 != L).sum()),
                old_brow_mm2=round(float(ar[old].sum()), 2))
    d = dict(d); d["l"] = L2
    log(f"  {name}: {info}")
    return d, info


if __name__ == "__main__":
    a = sys.argv; ind, outd = Path(a[1]), Path(a[2]); outd.mkdir(parents=True, exist_ok=True)
    names = a[3].split(",") if len(a) > 3 else list(BROWS)
    rep = {}
    for part in ("bride", "groom"):
        d = r6.load(ind / f"{part}.npz")
        for nm in names:
            if BROWS[nm][0] != part: continue
            d, rep[nm] = run(d, nm, BROWS[nm], str(r6.H / "work" / f"brow2_{nm}.jpg"))
        print(part, "edges", r6.edge_stats(d["f"]), "faces", len(d["f"]))
        r6.save(outd / f"{part}.npz", d)
    json.dump(rep, open(outd / "brows.json", "w"), indent=1)
