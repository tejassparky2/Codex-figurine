"""Stage 3: teeth = the recessed band between the lip edges (recess under a closed envelope over the lips, 3.5 mm),
outline snapped to the height step at the lip edge (watershed), lips and everything round it skin."""
import json, sys, numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import geo, decal, mouth_trace as MT
PPM, HALF = MT.PPM, MT.HALF


def trace(nm):
    """the old white = teeth + lip spill. Its lower edge (the lower lip line) is right; the upper edge of the teeth is
    the height step under the upper lip, found by a watershed between a marker just above the lower edge (teeth) and
    a marker along the top of the old white / above it (lip)."""
    z = np.load(f"maps/mouth_{nm}.npz"); Hm = z["Hm"].astype(np.float32); grad = z["grad"]; seed = z["seed"]
    Hh, W = seed.shape; mk = np.zeros(seed.shape, np.int32)
    mk[~ndi.binary_dilation(seed, iterations=int(0.35 * PPM))] = 1
    cols = np.nonzero(seed.any(0))[0]
    yt = np.array([np.nonzero(seed[:, x])[0].min() for x in cols]); yb = np.array([np.nonzero(seed[:, x])[0].max() for x in cols])
    yt = ndi.median_filter(yt, 15); yb = ndi.median_filter(yb, 15)
    for x, t, bt in zip(cols, yt, yb):
        th = (bt - t) / PPM
        if th > 0.7: mk[int(bt - 0.5 * PPM):int(bt - 0.2 * PPM), x] = 2
        if th > 2.2: mk[t:int(t + 0.3 * (bt - t)), x] = 1
    T0 = mk == 2
    T = watershed(cv2.GaussianBlur(grad, (0, 0), 1.5), mk) == 2
    T = ndi.binary_opening(T, iterations=int(0.15 * PPM))
    lb, k = ndi.label(T); T = lb == (1 + np.argmax(ndi.sum(T, lb, range(1, k + 1))))
    T = ndi.gaussian_filter(ndi.binary_fill_holes(T).astype(np.float32), 0.10 * PPM) > 0.5
    return T, T0, Hm, grad, seed


if __name__ == "__main__":
    z = np.load(sys.argv[1]); V, F, L, par = z["v"], z["f"].astype(np.int64), z["l"].astype(np.int16), z["parent"]
    prot, keep, frm0 = z["prot"], z["frm"], z["frm0"]; per = geo.person_of(par)
    frames = json.load(open("mouth_frames.json")); tiles = []; rep = {}
    for nm, e in frames.items():
        p = geo.NAMES.index(nm); T, T0, Hm, grad, seed = trace(nm)
        t = cv2.cvtColor(np.clip(grad * 80, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        for m, col in ((seed, (255, 120, 0)), (T0, (0, 200, 0)), (T, (0, 0, 255))):
            cn, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(t, cn, -1, col, 1)
        tiles.append(t[350:750, 150:950])
        fm = decal.Frame(e["c"], e["r"], e["u"], e["n"], HALF, PPM, Hm, gate=(-3.0, 0.6)); sd = decal.sdf(T, PPM)

        def vmask(V_, F_, arr):
            m = np.zeros(len(V_), bool); m[F_[arr[2] == p].ravel()] = True; return m
        V, F, (L, par, per, prot, keep, frm0) = decal.apply(V, F, [L, par, per, prot, keep, frm0], fm, vmask, lambda a, b: [fm.s(sd, a, b)], 14.0)
        cen = V[F].mean(1); sel = np.flatnonzero((np.linalg.norm(cen - fm.c, axis=1) < 14.0) & (per == p))
        ok, a, b = fm.on_surface(cen[sel]); dd = np.full(len(sel), 9.0); dd[ok] = fm.s(sd, a[ok], b[ok])
        inside = ok & (dd < 0); ring = ok & (dd >= 0) & (np.abs(a) < 10.5) & (np.abs(b) < 5.0) & (L[sel] == geo.WHITE)
        L[sel[inside]] = geo.WHITE; L[sel[ring]] = geo.SKIN; prot[sel[inside | ring]] = True
        ys, xs = np.nonzero(T); rep[nm] = dict(width=float(np.ptp(xs) / PPM), height=float(2 * ndi.distance_transform_edt(T).max() / PPM), area=float(T.sum() / PPM ** 2))
        print(nm, rep[nm], "old white", seed.sum() / PPM ** 2)
    cv2.imwrite("base/teeth_trace.jpg", np.concatenate(tiles, 0))
    json.dump(rep, open("teeth_report.json", "w"), indent=1)
    np.savez(sys.argv[2], v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par, prot=prot, frm=keep, frm0=frm0)
