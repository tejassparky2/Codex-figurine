"""Per-eye tangent-frame height maps from the sculpt: fitted eyeball sphere, residual, relief."""
import json, numpy as np, cv2
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import geo
PPM = 30; HALF = 8.0

def fit_sphere(P):
    A = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1)
    x = np.linalg.lstsq(A, b, rcond=None)[0]; c = x[:3]; r = np.sqrt(x[3] + c @ c); return c, r

def hmap(P, c, r_, u_, n_, half=HALF, ppm=PPM, extra=None):
    """max-height map of points P in frame (c; r,u,n). returns h (nan = empty) and optional extra channel."""
    d = P - c; a = d @ r_; b = d @ u_; h = d @ n_
    W = int(2 * half * ppm); ix = ((a + half) * ppm).astype(int); iy = ((half - b) * ppm).astype(int)
    ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < W) & (h > -4) & (h < 4)
    Hm = np.full((W, W), -np.inf); o = np.argsort(h[ok]); idx = np.flatnonzero(ok)[o]
    Hm[iy[idx], ix[idx]] = h[idx]
    src = np.full((W, W), -1, np.int64); src[iy[idx], ix[idx]] = idx
    bad = ~np.isfinite(Hm)
    if bad.any():
        j = ndi.distance_transform_edt(bad, return_distances=False, return_indices=True)
        Hm = Hm[j[0], j[1]]; src = src[j[0], j[1]]
    return Hm, src

if __name__ == "__main__":
    V, F, L, par = geo.load(); per = geo.person_of(par)
    N, A = geo.normals(V, F)
    vn = np.zeros_like(V)
    for k in range(3): np.add.at(vn, F[:, k], N * A[:, None])
    vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
    vper = np.zeros(len(V), np.int8); vper[F[:, 0]] = per; vper[F[:, 1]] = per; vper[F[:, 2]] = per
    pos = json.load(open("eye_pos.json")); tree = cKDTree(V)
    order = ["grandpa", "grandma", "dad", "mom", "girl", "boy"]
    out = {}; tiles = []
    for nm, _ in geo.EYES:
        p = geo.NAMES.index(nm.split("_")[0]); c0 = np.array(pos[nm]["c"]); n0 = np.array(pos[nm]["n"])
        idx = np.array(tree.query_ball_point(c0, 9.0)); idx = idx[(vper[idx] == p)]
        P = V[idx]; nn = vn[idx]
        best = None
        for off in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1.5, 1), (-1.5, 1), (1.5, -1), (-1.5, -1)]:
            cc = c0 + np.array([off[0], 0, off[1]])
            dd = np.linalg.norm(P - cc, axis=1); sel = dd < 1.8
            if sel.sum() < 50: continue
            ok_ = True
            for tol in (0.3, 0.2, 0.12, 0.08, 0.08, 0.08):
                cs, rs = fit_sphere(P[sel])
                if not (2.5 < rs < 7): ok_ = False; break
                res = np.linalg.norm(P - cs, axis=1) - rs
                sel = (np.abs(res) < tol) & (np.linalg.norm(P - c0, axis=1) < 5.5) & (((P - cs) / rs * nn).sum(1) > 0.9)
                if sel.sum() < 50: ok_ = False; break
            if ok_ and (best is None or sel.sum() > best[0]): best = (sel.sum(), cs, rs, sel)
        _, cs, rs, sel = best
        c0 = cs + rs * (lambda d: d / np.linalg.norm(d))(P[sel].mean(0) - cs)
        out[nm] = dict(sc=cs.tolist(), sr=float(rs), c0=c0.tolist(), n0=n0.tolist(), ninl=int(sel.sum()))
        print(nm, "sphere r %.2f" % rs, "inliers", sel.sum())
    # frames
    for i in range(0, len(geo.EYES), 2):
        a, b = geo.EYES[i][0], geo.EYES[i + 1][0]
        sR, sL = np.array(out[a]["sc"]), np.array(out[b]["sc"])
        xh = (sL - sR); xh /= np.linalg.norm(xh); uh = np.array([0, 0, 1.0]) - xh[2] * xh; uh /= np.linalg.norm(uh)
        for nm in (a, b):
            n = np.array(out[nm]["n0"]); n -= (n @ uh) * uh * 0  # keep
            # eye normal = direction sphere centre -> c0 hit
            n = np.array(out[nm]["c0"]) - np.array(out[nm]["sc"]); n /= np.linalg.norm(n)
            if getattr(geo, "HEAD_N", False):      # couple r5: turned heads, both eyes seen along the head-frame normal
                n = np.array(out[nm]["n0"], float); n /= np.linalg.norm(n)
            r = np.cross(uh, n); r /= np.linalg.norm(r); u = np.cross(n, r)
            if r[0] < 0: r = -r; u = np.cross(n, r) * -1
            out[nm].update(n=n.tolist(), r=r.tolist(), u=u.tolist(), c=(np.array(out[nm]["sc"]) + n * out[nm]["sr"]).tolist())
            print(nm, "n", np.round(n, 2), "r", np.round(r, 2), "u", np.round(u, 2))
    json.dump(out, open("eye_frames.json", "w"), indent=1)
    for nm, _ in geo.EYES:
        e = out[nm]; p = geo.NAMES.index(nm.split("_")[0]); c = np.array(e["c"])
        idx = np.array(tree.query_ball_point(c, 13.0)); idx = idx[(vper[idx] == p) & (vn[idx] @ np.array(e["n"]) > -0.2)]
        Hm, src = hmap(V[idx], c, np.array(e["r"]), np.array(e["u"]), np.array(e["n"]))
        np.save(f"maps/h_{nm}.npy", Hm.astype(np.float32))
        W = Hm.shape[0]; yy, xx = np.mgrid[0:W, 0:W]; a = xx / PPM - HALF; b = HALF - yy / PPM
        # sphere height at (a,b) in this frame
        cs = np.array(e["sc"]) - c; ca, cb, cn = cs @ np.array(e["r"]), cs @ np.array(e["u"]), cs @ np.array(e["n"])
        rr = e["sr"] ** 2 - (a - ca) ** 2 - (b - cb) ** 2
        hs = np.where(rr > 0, cn + np.sqrt(np.maximum(rr, 0)), -9)
        res = Hm - hs
        np.save(f"maps/res_{nm}.npy", res.astype(np.float32))
        sm = cv2.GaussianBlur(Hm, (0, 0), 0.06 * PPM)
        lap = cv2.Laplacian(sm, cv2.CV_64F, ksize=3) * PPM * PPM / 4
        t1 = np.clip(128 + res * 300, 0, 255).astype(np.uint8)
        t2 = np.clip(128 + lap * 40, 0, 255).astype(np.uint8)
        t = np.concatenate([cv2.cvtColor(t1, cv2.COLOR_GRAY2BGR), cv2.cvtColor(t2, cv2.COLOR_GRAY2BGR)], 1)
        cv2.putText(t, nm, (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2); tiles.append(t)
    import rt
    cv2.imwrite("base/eye_res.jpg", rt.grid(tiles, 2), [cv2.IMWRITE_JPEG_QUALITY, 92])
