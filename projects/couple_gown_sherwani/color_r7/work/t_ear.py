import sys, os, numpy as np, cv2
sys.path.insert(0, '.')
import r6, hmap, relief
d = r6.load('../color_r6/out/bride.npz'); V, F, L = d['v'], d['f'], d['l']; cen = V[F].mean(1)
c = np.array([-21.0, -10.5, 87.0])
near = r6.ball(V, F, c, 4.5, cen)
g = near & (L == r6.GOLD)
comp, n = r6.components(F, g); idx = np.flatnonzero(g); _, ar = r6.normals(V, F)
sz = np.bincount(comp[idx], ar[idx], n); print('gold comps', np.round(np.sort(sz)[::-1][:8], 3))
big = np.argmax(sz); seedf = np.zeros(len(F), bool); seedf[idx[comp[idx] == big]] = True
print('earring gold centre', np.round(cen[seedf].mean(0), 2), 'bbox', np.round(cen[seedf].min(0), 2), np.round(cen[seedf].max(0), 2))
nrm = relief.frame_normal(V, F, seedf); print('normal', np.round(nrm, 3))
cc = cen[seedf].mean(0)
for ppm in (80,):
    sel = r6.ball(V, F, cc, 7, cen)
    pr = hmap.Proj(V, F, cc, nrm, [0, 0, 1], 4.0, ppm, sel)
    ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0)
    seed = ok & seedf[fid]
    lab = np.where(ok, L[fid], -1)
    excl = np.zeros_like(ok)
    B, rel, peak = relief.trace(pr.H, seed, excl, ppm, dil=0.8, frac=0.2)
    print('peak', peak, 'B mm2', B.sum() / ppm**2, 'seed mm2', seed.sum() / ppm**2)
    relief.debug('work/ear_trace.jpg', pr, B, rel, seed, peak)
    col = np.array([[168,186,230],[16,14,14],[255,255,255],[51,204,255],[131,76,133]], np.uint8)
    im = np.where(ok[..., None], col[np.clip(lab, 0, 4)], 255).astype(np.uint8)
    hmap.contour(im, B, (0, 0, 255)); cv2.imwrite('work/ear_lab.jpg', im)
# --- ring ellipse by rays on the crease image
cr = hmap.crease(pr.H, ppm, 0.03); cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 20).astype(np.float32), (0, 0), 1.0)
big = cv2.resize(np.clip(cr * 25, 0, 255).astype(np.uint8), None, fx=2, fy=2)
big = cv2.cvtColor(big, cv2.COLOR_GRAY2BGR)
for k in range(0, 1280, 40):
    cv2.line(big, (k, 0), (k, 1279), (0, 80, 0) if k % 200 else (0, 200, 0), 1); cv2.line(big, (0, k), (1279, k), (0, 80, 0) if k % 200 else (0, 200, 0), 1)
cv2.imwrite('work/ear_crease_grid.jpg', big[0:700, 300:900])
np.save('work/ear_cr.npy', cr)
from scipy import ndimage as ndi
for thr in (1.5, 3.0):
    M = cr > thr
    lb, k = ndi.label(~M)
    pts = [(302, 150), (250, 150), (370, 150)]
    ids = sorted(set(int(lb[y, x]) for x, y in pts) - {0})
    sizes = [int((lb == i).sum()) for i in ids]
    R = np.isin(lb, ids)
    print('thr', thr, 'holes', ids, sizes, 'touch border', [bool((lb == i)[[0, -1], :].any() or (lb == i)[:, [0, -1]].any()) for i in ids])
    R2 = ndi.binary_fill_holes(ndi.binary_closing(R, iterations=6))
    im = cv2.cvtColor(np.clip(cr * 25, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
    hmap.contour(im, R2, (0, 0, 255)); hmap.contour(im, B, (255, 120, 0))
    cv2.imwrite(f'work/ear_ring_{thr}.jpg', im)
