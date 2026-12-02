"""Joint iris circle fit: one radius per person (both eyes), centre per eye, on the sculpted iris groove."""
import json, numpy as np, cv2
from scipy import ndimage as ndi
import geo, rt
PPM = 40; HALF = 8.0
th = np.linspace(0, 2 * np.pi, 240, endpoint=False)
out = {}; tiles = []
def prep(nm):
    z = np.load(f"maps/trace_{nm}.npz"); O = z["O"]; Hm = z["Hm"].astype(np.float64)
    sm = cv2.GaussianBlur(Hm, (0, 0), 0.05 * PPM); lap = cv2.Laplacian(sm, cv2.CV_64F, ksize=3) * PPM * PPM / 4
    Oi = ndi.binary_erosion(O, iterations=int(0.35 * PPM))
    Ef = cv2.GaussianBlur(np.clip(lap, 0, 5), (0, 0), 1.2) * Oi
    ys, xs = np.nonzero(O); return O, Oi, Ef, lap, ys.mean(), xs.mean()
def best_for(Ef, Oi, cy0, cx0, r, rng=2.4, step=0.08, c=None):
    W = Ef.shape[0]; best = (-1, 0, 0)
    dys = np.arange(-1.6, 1.61, step); dxs = np.arange(-rng, rng + .01, step)
    if c is not None: dys = c[0] + np.arange(-0.2, 0.21, 0.025); dxs = c[1] + np.arange(-0.2, 0.21, 0.025)
    for dy in dys:
        for dx in dxs:
            py = np.rint(cy0 + dy * PPM + r * PPM * np.sin(th)).astype(int); px = np.rint(cx0 + dx * PPM + r * PPM * np.cos(th)).astype(int)
            vis = Oi[np.clip(py, 0, W - 1), np.clip(px, 0, W - 1)]
            if vis.sum() < 200: continue
            s = Ef[py[vis], px[vis]].mean() * vis.mean() ** 0.3
            if s > best[0]: best = (s, dy, dx)
    return best
for i in range(0, 12, 2):
    a, b = geo.EYES[i][0], geo.EYES[i + 1][0]; A, B = prep(a), prep(b)
    kid = a.split("_")[0] in ("girl", "boy"); top = (-1,)
    for r in np.arange(0.9 if kid else 1.2, 1.45 if kid else 1.85, 0.05):
        sa = best_for(A[2], A[1], A[4], A[5], r); sb = best_for(B[2], B[1], B[4], B[5], r)
        if sa[0] + sb[0] > top[0]: top = (sa[0] + sb[0], r, sa, sb)
    _, r, sa, sb = top
    for nm, X, s in ((a, A, sa), (b, B, sb)):
        s = best_for(X[2], X[1], X[4], X[5], r, c=(s[1], s[2]))
        iy, ix = X[4] + s[1] * PPM, X[5] + s[2] * PPM
        out[nm] = dict(ir=float(r), ia=float(ix / PPM - HALF), ib=float(HALF - iy / PPM), score=float(s[0]))
        print(nm, out[nm])
        t = cv2.cvtColor(np.clip(128 + X[3] * 40, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        t = cv2.resize(t[120:-120, 80:-80], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        cnt, _ = cv2.findContours(X[0][120:-120, 80:-80].astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(t, [c_ * 2 for c_ in cnt], -1, (0, 0, 255), 1)
        cv2.circle(t, (int((ix - 80) * 2), int((iy - 120) * 2)), int(r * PPM * 2), (0, 220, 0), 1)
        tiles.append(rt.label(t, nm))
json.dump(out, open("pupil.json", "w"), indent=1)
cv2.imwrite("base/pupil_fit.jpg", rt.grid(tiles, 4), [cv2.IMWRITE_JPEG_QUALITY, 92])
