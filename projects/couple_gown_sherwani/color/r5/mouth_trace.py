"""Trace the teeth from the sculpt: the recessed surface between the lip edges. Frame per mouth = front box centre,
normal = mean surface normal. Outline = watershed on the height-step strength, seeded by the old white (eroded).
out: maps/mouth_<name>.npz, base/mouth_trace.jpg"""
import json, sys, numpy as np, cv2
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.segmentation import watershed
import geo, eyemap as EM
PPM = 50; HALF = 11.0
MOUTH = {"dad": (15.0, 110.2), "mom": (58.5, 99.7)}

if __name__ == "__main__":
    z = np.load(sys.argv[1]); V, F, L, par = z["v"], z["f"].astype(np.int64), z["l"], z["parent"]
    per = geo.person_of(par); N, A = geo.normals(V, F); cen = V[F].mean(1)
    vper = np.zeros(len(V), np.int8); vper[F.ravel()] = np.repeat(per, 3)
    vwhite = np.zeros(len(V), bool); vwhite[F[L == geo.WHITE].ravel()] = True
    tree = cKDTree(V); tiles = []; frames = {}
    for nm, (mx, mz) in MOUTH.items():
        p = geo.NAMES.index(nm)
        m = (per == p) & (L == geo.WHITE) & (np.abs(cen[:, 0] - mx) < 11) & (np.abs(cen[:, 2] - mz) < 5) & (cen[:, 1] < 0)
        c0 = (cen[m] * A[m, None]).sum(0) / A[m].sum()
        near = (per == p) & (np.linalg.norm(cen - c0, axis=1) < 9)
        n = (N[near] * A[near, None]).sum(0); n /= np.linalg.norm(n)
        # long axis of the old white = mouth direction
        d = cen[m] - c0; d -= np.outer(d @ n, n); w, vec = np.linalg.eigh((d * A[m, None]).T @ d)
        r = vec[:, -1]; r -= (r @ n) * n; r /= np.linalg.norm(r)
        if r[0] < 0: r = -r
        u = np.cross(n, r)
        if u[2] < 0: u = -u; r = -r
        frames[nm] = dict(c=c0.tolist(), r=r.tolist(), u=u.tolist(), n=n.tolist())
        idx = np.array(tree.query_ball_point(c0, 17.0)); idx = idx[vper[idx] == p]
        Hm, src = EM.hmap(V[idx], c0, r, u, n, HALF, PPM)
        seed = vwhite[idx][np.maximum(src, 0)] & (src >= 0)
        W = Hm.shape[0]; yy, xx = np.mgrid[0:W, 0:W]; b = HALF - yy / PPM
        seed &= np.abs(b) < 4.5
        seed = ndi.binary_fill_holes(ndi.binary_closing(seed, iterations=4))
        lb, k = ndi.label(seed); seed = lb == (1 + np.argmax(ndi.sum(seed, lb, range(1, k + 1))))
        sm = cv2.GaussianBlur(Hm, (0, 0), 1.5)
        gx = cv2.Sobel(sm, cv2.CV_64F, 1, 0, ksize=3) * PPM / 8; gy = cv2.Sobel(sm, cv2.CV_64F, 0, 1, ksize=3) * PPM / 8
        grad = np.hypot(gx, gy)
        np.savez(f"maps/mouth_{nm}.npz", Hm=Hm.astype(np.float32), seed=seed, grad=grad.astype(np.float32))
        t = cv2.cvtColor(np.clip(grad * 80, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        lap = cv2.Laplacian(cv2.GaussianBlur(Hm, (0, 0), 2.0), cv2.CV_64F, ksize=3) * PPM * PPM / 4
        t2 = cv2.cvtColor(np.clip(128 + lap * 40, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        t3 = cv2.cvtColor(np.clip(128 + (Hm - cv2.GaussianBlur(Hm, (0, 0), 60)) * 60, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        for im in (t, t2, t3):
            cn, _ = cv2.findContours(seed.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(im, cn, -1, (255, 120, 0), 1)
        tiles.append(np.concatenate([t, t2, t3], 1)[300:800])
    json.dump(frames, open("mouth_frames.json", "w"), indent=1)
    cv2.imwrite("base/mouth_trace.jpg", np.concatenate(tiles, 0), [cv2.IMWRITE_JPEG_QUALITY, 92])
