"""eyeball sphere trace (fam14 method) on the bride sculpt in her face frame: per eye a grid (hmap) of the sculpt,
sphere fit from a seed disc, region-grow within TOL of the sphere -> opening mask; images + json."""
import numpy as np, sys, json
from scipy import ndimage as ndi
from PIL import Image
sys.path.insert(0, 'color_r1e'); import r1e, rv, ffcam, hmap
PPM = 100; HALF = 2.6; TOL = float(sys.argv[3]) if len(sys.argv) > 3 else 0.05
z = r1e.load(sys.argv[1], 'bride'); V = z['V']; F = z['f'].astype(np.int64); L = z['l'].astype(np.int64)
cap = z['cap'].astype(bool)
o, eu, ev, en, _ = r1e.frame('bride')
def fit_sphere(P):
    A = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1)
    x = np.linalg.lstsq(A, b, rcond=None)[0]; c = x[:3]; return c, np.sqrt(x[3] + c @ c)
out = {}; tiles = []
for s, ab in (('l', (-4.05, -0.35)), ('r', (4.0, -0.35))):
    g = hmap.grid(V, F, ~cap, o, eu, ev, en, ab=ab, half=HALF, ppm=PPM)
    P = g['P']; ok = np.isfinite(P[..., 0]); A, B = g['a'], g['b']
    seed = ok & (np.hypot(A - ab[0], B - ab[1]) < 0.35)
    sel = seed.copy()
    for it in range(8):
        cs, rs = fit_sphere(P[sel])
        res = np.where(ok, np.linalg.norm(P - cs, axis=-1) - rs, 9)
        m = np.abs(res) < (0.15 if it < 3 else TOL)
        lb, _ = ndi.label(m); keep = np.unique(lb[seed & m]); keep = keep[keep > 0]
        sel = np.isin(lb, keep)
    sel = ndi.binary_fill_holes(ndi.binary_opening(sel, iterations=2))
    lb, n = ndi.label(sel); sz = ndi.sum(sel, lb, range(1, n + 1)); sel = lb == (1 + int(np.argmax(sz)))
    aa, bb = A[sel], B[sel]
    out[s] = dict(sphere_c=cs.tolist(), sphere_r=float(rs), a=[float(aa.min()), float(aa.max())],
                  b=[float(bb.min()), float(bb.max())], area_mm2=float(sel.sum()) / PPM ** 2)
    # per-column top/bottom of the opening
    cols = []
    for j in range(sel.shape[1]):
        c_ = sel[:, j]
        if c_.sum() > 2:
            cols.append([float(np.median(A[c_, j])), float(B[c_, j].max()), float(B[c_, j].min())])
    out[s]['cols'] = cols
    np.save(f'color_r1f/work/open_{s}.npy', np.stack([A, B, sel.astype(float), np.where(ok, res, np.nan)]))
    c = ffcam.cam(o, eu, ev, en, ab, HALF, 2 * int(HALF * PPM), fov_deg=1.0)
    lk = rv.Look(V, F, L)
    im = np.array(ffcam.shot(lk, c, mode='grey', ss=2)).astype(float)
    ed = sel ^ ndi.binary_erosion(sel)
    im2 = im.copy(); im2[ed] = [255, 0, 0]
    tiles.append(rv.label(Image.fromarray(im2.astype(np.uint8)), f'{s} sphere r {rs:.2f}'))
    rr = np.clip((np.where(ok, res, 0) + 0.3) / 0.6 * 255, 0, 255).astype(np.uint8)
    tiles.append(Image.fromarray(np.stack([rr] * 3, -1)))
    print(s, {k: (np.round(v, 3).tolist() if k != 'cols' else len(v)) for k, v in out[s].items()})
rv.grid(tiles, 2).save('color_r1f/work/p2.png')
json.dump(out, open('color_r1f/work/p2.json', 'w'))
