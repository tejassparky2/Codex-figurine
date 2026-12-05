"""B5 / B6: the bride's necklace (two rows of beads round the neck + a pendant).  r5u painted only part of it gold
(the upper row and both ends were skin, the gold edge ragged).  Now the whole necklace is traced on the sculpt:
  relief = height above a grey opening of the height map (a 1 mm disc rolls over the beads, not over the neck),
  candidate = relief > T_REL in the band that holds the r5u gold, merged (closing), outline snapped to the concave
  foot of the band by a watershed on the concavity image, smoothed; cut along it.  Two views (front, front-left of
  the image = her left side), each face edited by the view that sees it best.
usage: s_b56.py in_dir out_dir"""
import sys, json
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import r6, hmap, relief, snapview, smooth3d

C = (-9.0, -4.0, 76.0)          # neck front, necklace height
HALF, PPM = 6.0, 60
VIEWS = (0, 45)                # yaw (deg) of the view direction (a -30 view, for her right end, traced a false lobe
                               # of chest skin beside the hair curl (depth jump): dropped; the front view sees that end)
T_REL = 0.07                    # mm above the opened surface = bead
OPEN_MM = 1.0                   # radius of the rolling disc
SMOOTH = 0.12                   # mm blur of the necklace mask (0.07 kept the bead scallops: wiggle 0.26 rad/mm)
BAND_MM = 1.6                   # the necklace lies within this distance of the r5u gold (front view)


def view_dir(yaw):
    t = np.radians(yaw); return np.array([np.sin(t), -np.cos(t), 0.0])


def necklace_gold(d):
    """the r5u necklace paint = the gold component (in 3D) round the neck front, not the gown or the earring."""
    V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1); _, A = r6.normals(V, F)
    reg = r6.ball(V, F, C, 8.0, cen) & (L == r6.GOLD)
    comp, n = r6.components(F, reg); idx = np.flatnonzero(reg)
    best, bk = 1e9, -1
    for k in np.unique(comp[idx]):
        m = idx[comp[idx] == k]
        if A[m].sum() < 1.0: continue
        dist = np.linalg.norm(cen[m].mean(0) - np.array(NECK_GOLD_AT))
        if dist < best: best, bk = dist, k
    out = np.zeros(len(F), bool); out[idx[comp[idx] == bk]] = True
    return out


NECK_GOLD_AT = (-9.25, -3.95, 75.5)     # centroid of the r5u necklace paint


def trace(d, yaw, ngold, dbg=None):
    V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1)
    sel = r6.ball(V, F, C, 1.5 * HALF, cen)
    n = view_dir(yaw)
    pr = hmap.Proj(V, F, C, n, [0, 0, 1], HALF, PPM, sel)
    ok = pr.ids >= 0; lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
    H = np.where(ok, pr.H, np.nanmin(pr.H[ok]) - 2).astype(np.float32)
    k = int(OPEN_MM * PPM); se = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))
    rel = np.where(ok, H - cv2.morphologyEx(H, cv2.MORPH_OPEN, se), 0)
    # a depth jump (chin over the neck, gown edge) also stands above the opening: keep pixels whose surround is
    # continuous (no jump > 0.6 mm within 3 px)
    jump = (ndi.maximum_filter(H, 7) - ndi.minimum_filter(H, 7)) > 0.6
    gold = ok & ngold[np.maximum(pr.ids, 0)]
    neckish = ok & ((lab == r6.SKIN) | gold)
    cand = (rel > T_REL) & neckish & ~ndi.binary_dilation(jump, iterations=2)
    cand = ndi.binary_closing(cand, iterations=int(0.12 * PPM)) & neckish
    # the band: components of cand that touch the r5u necklace gold (gold pixels that are themselves beads)
    seed = gold & cand
    lb, nl = ndi.label(cand)
    keep = np.unique(lb[seed & (lb > 0)])
    B0 = np.isin(lb, keep) & (lb > 0)
    B0 = ndi.binary_fill_holes(B0)
    # snap to the foot crease: watershed between B0 eroded and skin far from it
    crb = cv2.GaussianBlur(np.clip(np.nan_to_num(hmap.crease(pr.H, PPM, 0.03)), 0, 30).astype(np.float32), (0, 0), 1.0)
    mk = np.zeros(lab.shape, np.int32)
    mk[~ndi.binary_dilation(B0, iterations=int(0.25 * PPM)) | ~neckish] = 1
    mk[ndi.binary_erosion(B0, iterations=int(0.12 * PPM))] = 2
    B = watershed(crb, mk) == 2
    B = ndi.binary_fill_holes(B)
    B = ndi.gaussian_filter(B.astype(np.float32), SMOOTH * PPM) > 0.5
    if dbg:
        a = hmap.vis(np.clip(rel, 0, 0.5), 0, 0.5); e = cv2.cvtColor(np.clip(crb * 30, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        for im in (a, e):
            hmap.contour(im, gold, (0, 200, 255)); hmap.contour(im, B, (0, 0, 255))
        cv2.imwrite(dbg, np.concatenate([a, e], 1))
    return pr, B & neckish, sel, n


def run(d, log=print, dbgdir=None):
    rep = {}
    for yaw in VIEWS:
        ngold = necklace_gold(d)
        pr, B, sel, n = trace(d, yaw, ngold, f"{dbgdir}/b56_{yaw}.jpg" if dbgdir else None)
        V, F, L = d["v"], d["f"], d["l"]
        N, _ = r6.normals(V, F)
        dots = np.stack([N @ view_dir(t) for t in VIEWS], 1)
        own = np.argmax(dots, 1) == VIEWS.index(yaw)       # n points to the camera: the most facing view owns the face
        may = sel & own & ((L == r6.SKIN) | ngold) & ~d["protect"] & ~d["cap"]
        d, a = relief.paint_h(d, pr, B, pr.H, r6.GOLD, r6.SKIN, may, PPM, t0=-10.0, m_out=0.02, m_in=0.0, deep=0.4,
                              ring_mm=0.5, log=log)
        rep[f"view{yaw}_necklace_mm2"] = round(float(B.sum()) / PPM ** 2, 2); rep[f"view{yaw}_faces_added"] = a
    V, F, L = d["v"], d["f"], d["l"]
    reg = r6.ball(V, F, C, 7.0, V[F].mean(1))
    L2 = r6.clean_specks(V, F, L, reg, [r6.SKIN, r6.GOLD], 0.15, keep=d["protect"] | d["cap"], log=log)
    rep["speck_faces"] = int((L2 != L).sum()); d = dict(d); d["l"] = L2
    log(f"  necklace: {rep}")
    # B6 circle: the gown strap's edge on her left shoulder (gold / skin), snapped to its sculpted edge, front view
    # no sculpted crease runs there (the r5 design edge crosses the cape's folds), so the edge is smoothed on the mesh
    reg = r6.ball(d["v"], d["f"], STRAP_C, STRAP_R, d["v"][d["f"]].mean(1))
    d, info = smooth3d.smooth(d, reg, r6.GOLD, r6.SKIN, iters=STRAP_IT, log=log)
    rep["strap_smooth"] = info
    # B6: the lower edge of the hair that hangs behind her neck onto her left shoulder (black over skin / gown):
    # snapped to the sculpted edge in three views
    vds = [snapview.view_dir(y) for y in HAIR_VIEWS]
    for i, vd in enumerate(vds):
        d, info = snapview.snap(d, HAIR_C, vd, 3.5, 70, r6.BLACK, [r6.SKIN, r6.GOLD], er_mm=0.2, smooth_mm=0.08,
                                views=vds, vi=i, dbg=f"{dbgdir}/b6_hair_{HAIR_VIEWS[i]}.jpg" if dbgdir else None, log=log)
        rep[f"hair_view{HAIR_VIEWS[i]}"] = info
    log(f"  hair: {rep}")
    return d, rep


HAIR_C = (-4.5, 0.5, 76.5)
STRAP_C = (-4.25, 1.46, 75.76)
STRAP_R = 3.4              # mm round the strap edge (the edge runs 7.6 mm over the shoulder top)
STRAP_IT = 80
# tried: snapping it to the cape's diagonal crease (watershed, markers eroded 0.9 mm): two parallel creases, the
# line jumped between them (wiggle 0.94 rad/mm); front-view blur 0.3 mm: 0.22 rad/mm (the shoulder top is unseen)
HAIR_VIEWS = ()            # tried (0, 35, 70): the hair edge bulged 0.3 mm onto the skin at y0 (crease too weak there): dropped


if __name__ == "__main__":
    ind, outd = Path(sys.argv[1]), Path(sys.argv[2]); outd.mkdir(parents=True, exist_ok=True)
    db = r6.load(ind / "bride.npz")
    db, rep = run(db, dbgdir=str(r6.H / "work"))
    print("edges bride", r6.edge_stats(db["f"]))
    r6.save(outd / "bride.npz", db)
    import shutil; shutil.copy(ind / "groom.npz", outd / "groom.npz")
    json.dump(rep, open(outd / "b56.json", "w"), indent=1)
