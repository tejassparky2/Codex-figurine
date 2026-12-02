"""Stage 7: raised hair pieces the general pass could not reach, traced like the brows: grandpa's sculpted sideburns
in front of both ears (round 13 had one as a ragged patch and the other skin).  A piece = the plateau that stands
above a membrane stretched over the skin round it, grown from a seed point on it, outline snapped to the crease at
its foot (watershed), cut into the mesh and painted the hair colour.
usage: python s7_local.py in.npz out.npz"""
import sys, numpy as np, cv2
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree
from skimage.segmentation import watershed
import geo, decal, eyemap as EM
PPM = 40; HALF = 7.0
SPOTS = [("grandpa_sideburn_R", 0, geo.SILVER, (-80.3, -7.3, 114.5)), ("grandpa_sideburn_L", 0, geo.SILVER, (-46.72, 1.27, 114.74))]


def membrane(Hm, M):
    ds = 2; h = Hm[::ds, ::ds]; m = M[::ds, ::ds].copy(); m[0] = m[-1] = False; m[:, 0] = m[:, -1] = False
    idx = -np.ones(h.shape, int); n = int(m.sum()); idx[m] = np.arange(n)
    ys, xs = np.nonzero(m); rows = []; cols = []; vals = []; rhs = np.zeros(n)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        j = idx[ys + dy, xs + dx]; inside = j >= 0
        rows.append(np.arange(n)[inside]); cols.append(j[inside]); vals.append(-np.ones(inside.sum()))
        rhs[~inside] += h[ys + dy, xs + dx][~inside]
    rows.append(np.arange(n)); cols.append(np.arange(n)); vals.append(4 * np.ones(n))
    A = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n)).tocsr()
    out = h.copy(); out[m] = spsolve(A, rhs)
    return cv2.resize(out.astype(np.float32), Hm.shape[::-1], interpolation=cv2.INTER_LINEAR)


if __name__ == "__main__":
    z = np.load(sys.argv[1]); V, F, L, par = z["v"], z["f"].astype(np.int64), z["l"].astype(np.int16), z["parent"]
    prot, keep, frm0 = z["prot"], z["frm"], z["frm0"]; per = geo.person_of(par)
    perfix = z["perfix"] if "perfix" in z.files else np.zeros(len(F), bool)
    tiles = []
    for name, p, lab, c in SPOTS:
        c = np.array(c); N, A = geo.normals(V, F); cen = V[F].mean(1)
        near = (per == p) & (np.linalg.norm(cen - c, axis=1) < 4.0) & ~frm0
        n = (N[near] * A[near, None]).sum(0); n /= np.linalg.norm(n)
        u = np.array([0, 0, 1.0]) - n[2] * n; u /= np.linalg.norm(u); r = np.cross(u, n)
        vok = np.zeros(len(V), bool); vok[F[(per == p) & ~frm0].ravel()] = True
        vi = np.flatnonzero(vok & (np.linalg.norm(V - c, axis=1) < 12.0)); vi = vi[(V[vi] - c) @ n > -3.0]
        Hm, src = EM.hmap(V[vi], c, r, u, n, HALF, PPM); Hm = cv2.GaussianBlur(Hm, (0, 0), 1.0)
        W = Hm.shape[0]; yy, xx = np.mgrid[0:W, 0:W]
        seed = np.hypot(yy - W / 2, xx - W / 2) < 1.0 * PPM
        B = seed.copy(); win = np.hypot(yy - W / 2, xx - W / 2) < (HALF - 1.2) * PPM
        for it in range(10):
            M = ndi.binary_dilation(B, iterations=int(1.0 * PPM)) & win
            rel = Hm - membrane(Hm, M)
            pl = np.percentile(rel[ndi.binary_erosion(B, iterations=6)], 60)
            cand = ndi.binary_closing((rel > max(0.06, 0.3 * pl)) & M, iterations=3)
            lb, k = ndi.label(cand); B2 = ndi.binary_fill_holes(lb == lb[W // 2, W // 2]) if lb[W // 2, W // 2] else B
            if (B2 ^ B).sum() < 30: B = B2; break
            B = B2
        sm = cv2.GaussianBlur(Hm, (0, 0), 0.05 * PPM); lap = cv2.Laplacian(sm, cv2.CV_64F, ksize=3) * PPM * PPM / 4
        ys_, xs_ = np.nonzero(B); ytop = ys_.min() + int(0.8 * PPM)
        mk = np.zeros(B.shape, np.int32)
        below = ~ndi.binary_dilation(B, iterations=int(0.7 * PPM)) & (yy >= ytop)
        above = (yy < ytop) & ((xx < xs_.min() - 3.0 * PPM) | (xx > xs_.max() + 3.0 * PPM))
        mk[below | above | ~win] = 1
        mk[ndi.binary_erosion(B, iterations=int(0.5 * PPM))] = 2
        B = (watershed(cv2.GaussianBlur(np.clip(lap, 0, 8), (0, 0), 2.0), mk) == 2) & win
        B = ndi.gaussian_filter(ndi.binary_opening(B, iterations=5).astype(np.float32), 0.1 * PPM) > 0.5
        # the sideburn runs up into the hair behind the glasses arm: fill each column from the traced lobe up to the hair
        vsil = np.zeros(len(V), bool); vsil[F[(per == p) & (L == lab)].ravel()] = True
        Hsil = vsil[vi][np.maximum(src, 0)] & ~B
        Bx = B.copy()
        for x in np.nonzero(B.any(0))[0]:
            yt = np.nonzero(B[:, x])[0].min(); up = np.nonzero(Hsil[:yt, x])[0]
            y0 = up.max() if len(up) else 0
            if yt - y0 < 6.0 * PPM: Bx[y0:yt, x] = True
        B = ndi.gaussian_filter(ndi.binary_closing(Bx, iterations=6).astype(np.float32), 0.15 * PPM) > 0.5
        print(name, "plateau %.2f mm, area %.1f mm2" % (pl, B.sum() / PPM ** 2), flush=True)
        t = cv2.cvtColor(np.clip(128 + lap * 40, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        cn, _ = cv2.findContours(B.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(t, cn, -1, (0, 0, 255), 1); tiles.append(t)
        fm = decal.Frame(c, r, u, n, HALF, PPM, Hm, gate=(-1.5, 0.6)); sd = decal.sdf(B, PPM)

        def vmask(V_, F_, arr):
            m = np.zeros(len(V_), bool); m[F_[arr[2] == p].ravel()] = True; m[F_[arr[5] | arr[3]].ravel()] = False; return m
        V, F, (L, par, per, prot, keep, frm0, perfix) = decal.apply(V, F, [L, par, per, prot, keep, frm0, perfix], fm, vmask, lambda a, b: [fm.s(sd, a, b)], 10.0)
        cen = V[F].mean(1); sel = np.flatnonzero((np.linalg.norm(cen - c, axis=1) < 10.0) & (per == p) & ~frm0 & ~prot)
        ok, a, b = fm.on_surface(cen[sel]); dd = np.full(len(sel), 9.0); dd[ok] = fm.s(sd, a[ok], b[ok])
        L[sel[ok & (dd < 0)]] = lab
        ring = ok & (dd >= 0) & (dd < 1.5) & (L[sel] == lab) & (np.hypot(a, b) < HALF - 1.5) & (b < 1.0)
        L[sel[ring]] = geo.SKIN
    cv2.imwrite("base/local_trace.jpg", np.concatenate(tiles, 1))
    np.savez(sys.argv[2], v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par, prot=prot, frm=keep, frm0=frm0, perfix=perfix)
