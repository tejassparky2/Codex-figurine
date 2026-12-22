import numpy as np
from scipy import ndimage as ndi
from PIL import Image
X0, Z1, PPM = -26, 126, 80
cls = np.load('r2/face_cls.npy')
for nm, (x0, x1, z0, z1) in {'R': (-15.5, -2.5, 103.0, 113.0), 'L': (1.5, 16.5, 105.0, 116.0)}.items():
    y, x, zz = np.load('r2/eye_depth_%s.npy' % nm)
    c0, c1 = int((x0 - X0)*PPM), int((x1 - X0)*PPM); r0, r1 = int((Z1 - z1)*PPM), int((Z1 - z0)*PPM)
    cl = cls[r0:r1, c0:c1]
    O = np.isin(cl, [1, 2]); lb, _ = ndi.label(O); sizes = np.bincount(lb.ravel()); sizes[0] = 0
    O = lb == sizes.argmax(); O = ndi.binary_fill_holes(O)
    core = ndi.binary_erosion(O, iterations=int(0.5*PPM)) & np.isfinite(y)
    Q = np.stack([x, y, zz], -1); use = core.copy()
    for it in range(6):
        P = Q[use]
        A = np.c_[2*P, np.ones(len(P))]; b = (P**2).sum(1); s = np.linalg.lstsq(A, b, rcond=None)[0]
        c = s[:3]; R = np.sqrt(s[3] + (c**2).sum())
        res = np.linalg.norm(Q - c, axis=-1) - R
        use = core & (np.abs(res) < max(0.04, 2.5*np.sqrt(np.nanmean(res[use]**2))))
        print('  it', it, use.sum(), 'rms %.3f' % np.sqrt(np.nanmean(res[use]**2)))
    print(nm, 'sphere c', np.round(c, 2), 'R %.2f' % R, 'core rms %.3f' % np.sqrt(np.nanmean(res[core]**2)),
          'res p5/p50/p95 in core', np.round(np.nanpercentile(res[core], [5, 50, 95]), 3))
    im = np.clip(0.5 + np.nan_to_num(res, nan=0)/1.0, 0, 1)
    rgb = np.stack([im]*3, -1); rgb[np.abs(res) < 0.05] = [0, 1, 0]
    Image.fromarray((rgb*255).astype('u1')).save('r2/eye_res_%s.png' % nm)
    np.save('r2/eye_res_%s.npy' % nm, res); np.save('r2/eye_sph_%s.npy' % nm, np.r_[c, R])
