"""Trace each eye from the sculpt: opening (eyeball surface exposed between the lids), iris ring (circle fit on the
sculpted groove). Writes maps/trace_<eye>.npz and base/eye_trace.jpg."""
import json, numpy as np, cv2
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import geo, eyemap as EM
PPM = 40; HALF = 8.0
CORNER_OPEN = 0.12        # round 14: 0.3 (blunt inner corners)

def sph_h(e, W, ppm=PPM, half=HALF):
    yy, xx = np.mgrid[0:W, 0:W]; a = xx / ppm - half; b = half - yy / ppm
    c = np.array(e["c"]); cs = np.array(e["sc"]) - c
    ca, cb, cn = cs @ np.array(e["r"]), cs @ np.array(e["u"]), cs @ np.array(e["n"])
    rr = e["sr"] ** 2 - (a - ca) ** 2 - (b - cb) ** 2
    return np.where(rr > 0, cn + np.sqrt(np.maximum(rr, 0)), -9.0), a, b

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        z_ = np.load(sys.argv[1]); V, F, L, par = z_["v"], z_["f"].astype(np.int64), z_["l"], z_["parent"]; fm = z_["frm0"]
    else:
        V, F, L, par = geo.load(); fm = np.load("out/frame_base.npy")
    per = geo.person_of(par)
    vper = np.zeros(len(V), np.int8); vper[F[:, 0]] = per; vper[F[:, 1]] = per; vper[F[:, 2]] = per
    vfr = np.zeros(len(V), bool); vfr[F[fm].ravel()] = True
    fr = json.load(open("eye_frames.json")); tree = cKDTree(V); tiles = []
    for nm, _ in geo.EYES:
        e = fr[nm]; p = geo.NAMES.index(nm.split("_")[0]); c = np.array(e["c"])
        idx = np.array(tree.query_ball_point(c, 13.0)); idx = idx[vper[idx] == p]
        P = V[idx]; rad = np.linalg.norm(P - np.array(e["sc"]), axis=1) - e["sr"]
        Pn = P[~vfr[idx]]                                               # glasses frames are not part of the face
        Hm, _ = EM.hmap(Pn, c, np.array(e["r"]), np.array(e["u"]), np.array(e["n"]), HALF, PPM)
        W = Hm.shape[0]; hs, a, b = sph_h(e, W); res = Hm - hs
        on = np.abs(res) < 0.2
        on = ndi.binary_opening(on, iterations=3)
        lb, k = ndi.label(on); cen = lb[W // 2 - 8:W // 2 + 8, W // 2 - 8:W // 2 + 8]; cen = cen[cen > 0]
        O = ndi.binary_fill_holes(lb == np.bincount(cen).argmax())
        O = ndi.binary_opening(O, iterations=int(CORNER_OPEN * PPM))       # cut leaks thinner than 2 x CORNER_OPEN; a small value keeps the corners pointed
        lb, k = ndi.label(O); O = lb == (1 + np.argmax(ndi.sum(O, lb, range(1, k + 1))))
        O = ndi.gaussian_filter(O.astype(np.float32), 0.12 * PPM) > 0.5
        # iris ring
        sm = cv2.GaussianBlur(Hm - hs * 0, (0, 0), 0.05 * PPM)
        lap = cv2.Laplacian(sm, cv2.CV_64F, ksize=3) * PPM * PPM / 4
        Oi = ndi.binary_erosion(O, iterations=int(0.3 * PPM))
        Ef = np.abs(cv2.GaussianBlur(lap, (0, 0), 1.0)); Ef = np.clip(Ef, 0, 6) * Oi
        ys, xs = np.nonzero(O); cy0, cx0 = ys.mean(), xs.mean()
        th = np.linspace(0, 2 * np.pi, 180, endpoint=False); best = (-1,)
        for r in np.arange(1.7, 3.4, 0.05):
            for dy in np.arange(-1.6, 1.61, 0.1):
                for dx in np.arange(-2.2, 2.21, 0.1):
                    py = (cy0 + dy * PPM + r * PPM * np.sin(th)).astype(int); pxx = (cx0 + dx * PPM + r * PPM * np.cos(th)).astype(int)
                    ok = (py >= 0) & (py < W) & (pxx >= 0) & (pxx < W)
                    vis = ok & Oi[np.clip(py, 0, W - 1), np.clip(pxx, 0, W - 1)]
                    if vis.sum() < 80: continue
                    s = Ef[py[vis], pxx[vis]].mean() * (vis.mean() ** 0.5)
                    if s > best[0]: best = (s, r, cy0 + dy * PPM, cx0 + dx * PPM)
        _, ir, iy, ix = best
        ia, ib = ix / PPM - HALF, HALF - iy / PPM
        ys, xs = np.nonzero(O)
        ow = (xs.max() - xs.min()) / PPM; oh = (ys.max() - ys.min()) / PPM
        print(f"{nm:10s} opening {ow:.2f} x {oh:.2f} mm area {O.sum() / PPM ** 2:.1f} mm2, iris r {ir:.2f} at ({ia:.2f},{ib:.2f}) score {best[0]:.2f}")
        np.savez(f"maps/trace_{nm}.npz", O=O, Hm=Hm.astype(np.float32), ir=ir, ia=ia, ib=ib)
        t = np.clip(128 + lap * 40, 0, 255).astype(np.uint8); t = cv2.cvtColor(t, cv2.COLOR_GRAY2BGR)
        cnt, _ = cv2.findContours(O.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(t, cnt, -1, (0, 0, 255), 1); cv2.circle(t, (int(ix), int(iy)), int(ir * PPM), (0, 200, 0), 1)
        cv2.putText(t, nm, (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2); tiles.append(t[100:-100, 60:-60])
    import rt
    cv2.imwrite("base/eye_trace.jpg", rt.grid(tiles, 4), [cv2.IMWRITE_JPEG_QUALITY, 92])
