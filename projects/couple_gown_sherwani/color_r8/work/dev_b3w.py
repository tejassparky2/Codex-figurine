"""dev: B3 wedge.  Front map (yaw 0) of the cape edge under her right curl: the band's skin-side foot is a strong valley;
the r7 gold stops up to ~1 mm short of it near the curl, leaving a skin wedge ON the cape.  Split the skin by the valley,
take the component holding the wedge seed, and watershed (crease) between gold+wedge and the rest of the skin.
usage: dev_b3w.py IN.npz OUT.npz [t_valley] [ppm]"""
import sys
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import hmap, relief, r6, crop
import g8_spots as S

C = np.array([-17.0, -11.0, 73.8])
SEED = None
BL0 = np.array([-17.434, -11.013, 72.672]); BL1 = np.array([-16.528, -10.995, 74.234])   # on the band's foot valley


def wedge(sub, t_v=4.0, ppm=160, half=2.5, seed_px=(270, 150), seed_ppm=100, sep=0.05, keep_r=0.08, R=1.6,
          smooth=0.25, dbg="work/b3w_dbg.jpg", log=print):
    V, F, L = sub["v"], sub["f"], sub["l"]; cen = V[F].mean(1)
    n = S.yaw_n(0)
    pr = hmap.Proj(V, F, C, n, [0, 0, 1], half, ppm, None)
    lab, ok = S.labmap(pr, L); W = pr.W
    A = ok & (lab == S.GOLD); Bm = ok & (lab == S.SKIN)
    cr = hmap.crease(pr.H, ppm, 0.05); crb = cv2.GaussianBlur(np.clip(cr, 0, 40), (0, 0), 1.0)
    valley = crb > t_v
    cut = Bm & ~ndi.binary_dilation(valley, iterations=max(1, int(sep * ppm)))
    cc, k = ndi.label(cut)
    sx, sy = int(seed_px[0] * ppm / seed_ppm), int(seed_px[1] * ppm / seed_ppm)
    wid = cc[sy, sx]
    if wid == 0:
        raise SystemExit(f"seed pixel {sx},{sy} not in a skin component")
    Wg = cc == wid
    # the band's foot valley ends under the curl; past its tip the skin runs on round the curl's outline (the lobe):
    # the wedge stops at the band line extended (3D points on the valley, front map)
    bx, by, _ = pr.pix(np.array([BL0, BL1]))
    yy, xx = np.mgrid[:W, :W]
    side = (bx[1] - bx[0]) * (yy - by[0]) - (by[1] - by[0]) * (xx - bx[0])
    Wg &= np.sign(side) == np.sign(side[sy, sx])
    sizes = ndi.sum(np.ones_like(cc), cc, range(1, k + 1)) / ppm ** 2
    log(f"    b3w: skin split into {k} parts, wedge {sizes[wid - 1]:.2f} mm2 (largest {sizes.max():.2f})")
    # region: the wedge grown by R mm (never further)
    reg = ndi.binary_dilation(Wg, iterations=int(R * ppm)) & ok
    mk = np.zeros((W, W), np.int32)
    dV = ndi.distance_transform_edt(~valley) / ppm
    mk[(Bm & ~Wg & (dV > keep_r)) | ~ok | (ok & ~A & ~Bm) | (~reg & Bm)] = 1
    mk[((A | Wg) & (dV > keep_r)) | (~reg & A)] = 2
    M = watershed(crb, mk) == 2
    M = ndi.gaussian_filter(M.astype(np.float32), max(0.03 * ppm, 0.5)) > 0.5
    M = np.where(reg, M, A)
    # 3D region: faces seen in reg (and unseen ones within `deep` handled by relief.paint)
    fn0, ar0 = r6.normals(V, F)
    vis = np.zeros(len(F), bool); vis[np.unique(pr.ids[reg & ok])] = True
    px, py, z = pr.pix(cen)
    inb = (px > 1) & (py > 1) & (px < W - 2) & (py < W - 2)
    inreg = np.zeros(len(F), bool)
    inreg[inb] = reg[np.round(py[inb]).astype(int), np.round(px[inb]).astype(int)]
    near = np.linalg.norm(cen - C, axis=1) < half * 1.5
    may = (vis | inreg) & near & np.isin(L, [S.GOLD, S.SKIN]) & ~sub["cap"] & (fn0 @ n > 0.1)
    old = L.copy()
    s2, nf = relief.paint(sub, pr, M, 0.6, S.GOLD, S.SKIN, may, ppm, log=log, deep=0.3)
    c2 = s2["v"][s2["f"]].mean(1)
    px, py, _ = pr.pix(c2); inb = (px > 1) & (py > 1) & (px < W - 2) & (py < W - 2)
    r3 = np.zeros(len(c2), bool); r3[inb] = ndi.binary_dilation(reg, iterations=int(0.2 * ppm))[np.round(py[inb]).astype(int), np.round(px[inb]).astype(int)]
    r3 &= np.linalg.norm(c2 - C, axis=1) < half * 1.5
    s2["l"] = r6.clean_specks(s2["v"], s2["f"], s2["l"], r3, labels=[S.GOLD, S.SKIN], max_mm2=0.03, log=log)
    if smooth:
        import csmooth
        fx = s2["protect"] & ~np.isin(s2["l"], [S.GOLD, S.SKIN])
        s2, _ = csmooth.smooth_line(s2, r3, S.GOLD, S.SKIN, sigma=smooth, min_len=0.6, name="b3w smooth", fixed=fx,
                                    artefact=0.03, keep_prot=False, log=log)
    _, ar = r6.normals(s2["v"], s2["f"])
    g0 = float(ar0[(old == S.GOLD) & near].sum()); g1 = float(ar[(s2["l"] == S.GOLD) & (np.linalg.norm(s2["v"][s2["f"]].mean(1) - C, axis=1) < half * 1.5)].sum())
    log(f"    b3w: gold {g0:.3f} -> {g1:.3f} mm2 within {half * 1.5:.2f} mm, +{nf} faces")
    if dbg:
        g = hmap.vis(np.clip(crb, 0, 30), 0, 15)
        hmap.contour(g, A, (0, 0, 255)); hmap.contour(g, Wg, (255, 0, 255)); hmap.contour(g, M, (0, 255, 0))
        hmap.contour(g, reg, (255, 0, 0)); cv2.circle(g, (sx, sy), 4, (0, 255, 255), -1)
        cv2.imwrite(dbg, g)
    return s2, dict(gold_before=round(g0, 3), gold_after=round(g1, 3), wedge_mm2=round(float(sizes[wid - 1]), 3), faces_added=nf)


if __name__ == "__main__":
    a = sys.argv
    t_v = float(a[3]) if len(a) > 3 else 4.0
    ppm = float(a[4]) if len(a) > 4 else 160
    d = r6.load(a[1])
    d2, _ = crop.on_crop(d, tuple(C), 9.0, lambda s: wedge(s, t_v=t_v, ppm=ppm)[0])
    r6.save(a[2], d2)
