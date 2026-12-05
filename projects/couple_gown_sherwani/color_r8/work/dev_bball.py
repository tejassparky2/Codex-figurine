"""dev: bride eyeballs: sphere fit to the white, white faces OFF the ball (lid walls) shown on yaw maps."""
import sys
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import numpy as np, cv2
import r6, hmap
import g8_spots as S
z = np.load('work/beye_r7.npz'); sub = {k: z[k] for k in z.files}
V, F, L = sub['v'], sub['f'], sub['l']; cen = V[F].mean(1)
fn, ar = r6.normals(V, F)
for nm, C, look in (('R', (-12.6, -16.5, 93.3), (-9.3, -16.2, 92.2)), ('L', (0.2, -11.0, 91.8), (2.0, -9.0, 90.0))):
    cc, rr, res = S.eyeball(V, F, L, C, r=4.5)
    d = cen - cc; dist = np.linalg.norm(d, axis=1); rad = (fn * d).sum(1) / dist; dev = dist - rr
    w = (L == 2) & (np.linalg.norm(cen - np.asarray(C), axis=1) < 5)
    off = w & ((np.abs(dev) > 0.15) | (rad < 0.85))
    print(nm, 'sphere', np.round(cc, 3), round(rr, 3), 'res', round(res, 4), 'white', round(ar[w].sum(), 3), 'off-ball white mm2', round(ar[off].sum(), 4))
    np.save(f'work/bball_{nm}.npy', np.r_[cc, rr])
    for yaw in (20, 0, -35, 35):
        pr = hmap.Proj(V, F, look, S.yaw_n(yaw), [0, 0, 1], 3.0, 100, None)
        ok = pr.ids >= 0; ids = np.maximum(pr.ids, 0)
        lab = np.where(ok, L[ids], -1)
        img = np.full(lab.shape + (3,), 240, np.uint8)
        pal = {0: (168, 186, 230), 1: (16, 14, 14), 2: (255, 255, 255), 3: (51, 204, 255), 4: (131, 76, 133)}
        for k, c in pal.items():
            img[lab == k] = c
        img[ok & off[ids]] = (0, 0, 255)
        img[ok & (lab == 0) & (np.abs(dev[ids]) < 0.15) & (rad[ids] > 0.9)] = (0, 200, 0)   # skin ON the ball
        cv2.imwrite(f'work/bball_{nm}_y{yaw}.png', img)
