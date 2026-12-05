import sys, os, shutil, numpy as np, cv2
sys.path.insert(0, '.')
from scipy import ndimage as ndi
import r6, hmap, relief, crop
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
shutil.copy('../color_r6/out/groom.npz', out + '/groom.npz')
d = r6.load('../color_r6/out/bride.npz')
C0 = np.array([-22.18, -9.33, 85.8])
def earring(sub, log=print):
    V, F, L = sub['v'], sub['f'], sub['l']; cen = V[F].mean(1)
    near = r6.ball(V, F, (-21.0, -10.5, 87.0), 4.5, cen)
    g = near & (L == r6.GOLD)
    comp, n = r6.components(F, g); idx = np.flatnonzero(g); _, ar = r6.normals(V, F)
    big = np.argmax(np.bincount(comp[idx], ar[idx], n)); seedf = np.zeros(len(F), bool); seedf[idx[comp[idx] == big]] = True
    nrm = relief.frame_normal(V, F, seedf); cc = cen[seedf].mean(0); ppm = 80
    sel = r6.ball(V, F, cc, 7, cen)
    pr = hmap.Proj(V, F, cc, nrm, [0, 0, 1], 4.0, ppm, sel)
    ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0); lab = np.where(ok, L[fid], -1)
    seed = ok & seedf[fid]
    B0, rel, peak = relief.trace(pr.H, seed, np.zeros_like(ok), ppm, dil=0.8, frac=0.2)
    cr = hmap.crease(pr.H, ppm, 0.03); cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 20).astype(np.float32), (0, 0), 1.0)
    lb, k = ndi.label(~(cr > 3.0))
    ids = sorted(set(int(lb[y, x]) for x, y in [(302, 150), (250, 150), (370, 150)]) - {0})
    Bm = ndi.binary_fill_holes(ndi.binary_closing(np.isin(lb, ids), iterations=6)) & ok
    Bm = ndi.gaussian_filter(Bm.astype(np.float32), 1.5) > 0.5
    other = ok & (lab != r6.GOLD) & (lab >= 0)
    _, (iy, ix) = ndi.distance_transform_edt(~other, return_indices=True)
    lab_out = np.where(ok, lab[iy, ix], -1).astype(np.int16)
    may = sel & ~sub['protect'] & ~sub['cap']
    s2, added = relief.paint_h(sub, pr, Bm, pr.H - rel, r6.GOLD, lab_out, may, ppm, t0=0.06, m_out=0.03, m_in=0.12,
                               ring_mm=0.6, deep=1.0, out_faces=seedf | (near & (L == r6.GOLD)), log=log)
    log(f'    earring: B {Bm.sum() / ppm**2:.2f} mm2, old gold seen {seed.sum() / ppm**2:.2f} mm2, +{added} faces')
    return s2
d, _ = crop.on_crop(d, C0, 8.0, earring)
r6.save(out + '/bride.npz', d)
