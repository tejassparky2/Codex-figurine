"""bride-3: the sculpted hair lock hanging in front of her right ear -> black, outline on its crease."""
import sys, os, shutil, numpy as np, cv2
sys.path.insert(0, '.')
from scipy import ndimage as ndi
import r6, hmap, relief, crop
ind, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
THR = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
T0 = float(sys.argv[4]) if len(sys.argv) > 4 else 0.05
shutil.copy(ind + '/groom.npz', out + '/groom.npz')
d = r6.load(ind + '/bride.npz')
C = np.array([-20.3, -11.7, 89.6])
def lock(sub, log=print):
    V, F, L = sub['v'], sub['f'], sub['l']; cen = V[F].mean(1)
    near = r6.ball(V, F, C, 2.0, cen)
    nrm = relief.frame_normal(V, F, near); ppm = 100
    sel = r6.ball(V, F, C, 5, cen)
    pr = hmap.Proj(V, F, C, nrm, [0, 0, 1], 2.4, ppm, sel)
    ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0); lab = np.where(ok, L[fid], -1)
    cr = hmap.crease(pr.H, ppm, 0.03); cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 20).astype(np.float32), (0, 0), 1.0)
    lb, k = ndi.label(~(cr > THR) & ok)
    lid = int(lb[250, 210]); log(f'    lock component {lid}, {(lb == lid).sum() / ppm**2:.2f} mm2')
    Bm = ndi.binary_fill_holes(ndi.binary_closing(lb == lid, iterations=6)) & ok
    Bm = ndi.gaussian_filter(Bm.astype(np.float32), 1.5) > 0.5
    # grow up into the hair mass across the top crease (already black: no change there)
    blk = ok & (lab == r6.BLACK)
    blk_h = blk & ~ndi.binary_dilation(lb == lid, iterations=int(0.05 * ppm))
    bl, nb = ndi.label(blk_h); szb = ndi.sum(blk_h, bl, range(1, nb + 1))
    hair = np.isin(bl, 1 + np.flatnonzero(szb > 0.5 * ppm**2))
    Bm = Bm | (ndi.binary_dilation(Bm, iterations=int(0.3 * ppm)) & hair)
    # close the thin crease band between the lock top and the hair band above it
    Bm = (ndi.binary_closing(Bm | hair, iterations=int(0.15 * ppm)) & ndi.binary_dilation(Bm, iterations=int(0.4 * ppm)) & ok) | Bm
    Bm = ndi.gaussian_filter(Bm.astype(np.float32), 1.0) > 0.5
    lab_out = np.where(ok & blk & ~hair & ~Bm, r6.SKIN, -1).astype(np.int16)
    vis = hmap.vis(pr.H); hmap.contour(vis, Bm, (0, 0, 255)); hmap.contour(vis, blk, (255, 128, 0))
    cv2.imwrite('work/lock_B.jpg', np.concatenate([vis, hmap.vis(cr, 0, 10)], 1))
    may = sel & ~sub['protect'] & ~sub['cap'] & np.isin(L, [r6.BLACK, r6.SKIN])
    # cheek surface under the lock (thin plate through the surround) -> the walls are painted down to t0 above it
    Mk = ndi.binary_dilation(Bm, iterations=int(0.3 * ppm)) & ~hair
    base = hmap.biharm(pr.H, Mk)
    rel = pr.H - base
    log(f'    lock relief: p50 {np.nanpercentile(rel[Bm], 50):.3f} p95 {np.nanpercentile(rel[Bm], 95):.3f} mm')
    s2, added = relief.paint_h(sub, pr, Bm, base, r6.BLACK, lab_out, may, ppm, t0=T0, m_out=0.2, m_in=0.1,
                               ring_mm=0.5, deep=1.2, log=log)
    log(f'    lock: B {Bm.sum() / ppm**2:.2f} mm2, +{added} faces')
    V2, F2 = s2['v'], s2['f']; c2 = V2[F2].mean(1)
    reg = np.linalg.norm(c2 - np.array([-21.3, -9.5, 87.8]), axis=1) < 4.6
    s2 = dict(s2); s2['l'] = r6.clean_specks(V2, F2, s2['l'], reg, [r6.GOLD, r6.BLACK], 0.7, keep=s2['protect'] | s2['cap'], log=log)
    return s2
d, _ = crop.on_crop(d, C, 6.0, lock)
r6.save(out + '/bride.npz', d)
