"""Height maps of the sculpt in a local frame (GPU face-id render, near-orthographic) and the way back: an outline
drawn on the map is cut into the mesh (conforming split, watertight) and labelled.

    pr = Proj(V, F, c, n, up, half, ppm)      # camera looking along -n at c
    pr.H (h above c along n, nan = background), pr.ids, pr.P (hit points)
    base = membrane(pr.H, M) / biharm(pr.H, M)  # surface without the feature inside mask M
    V, F, arrays, newA = pr.apply(V, F, sdf, arrays, allow_v)   # cut along sdf = 0 (mm, < 0 inside)
"""
import math
import numpy as np
import cv2
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
import rt, cut
from pipeline.camera import Camera
from pipeline import model as M
from pipeline.render import Renderer


class Proj:
    def __init__(self, V, F, c, n, up, half, ppm, sel=None, fov_deg=3.0):
        """sel: faces to draw (bool); None = all."""
        c = np.asarray(c, float); n = np.asarray(n, float); n /= np.linalg.norm(n)
        d = -n; s = np.cross(d, up); s /= np.linalg.norm(s); u = np.cross(s, d)
        self.c, self.n, self.s, self.u = c, n, s, u
        W = int(round(2 * half * ppm)); self.W = W; self.half = half; self.ppm = ppm
        fov = math.radians(fov_deg); dist = half / math.tan(fov / 2)
        eye = c - d * dist
        self.cam = Camera(eye.tolist(), d.tolist(), s.tolist(), u.tolist(), fov, W, W, near=dist * 0.5, far=dist * 1.6)
        Fd = F if sel is None else F[sel]
        self.fmap = np.arange(len(F)) if sel is None else np.flatnonzero(sel)
        m = M.Model(np.asarray(V, np.float32), np.asarray(Fd, np.int32), np.zeros(len(Fd), np.int16), ["#808080"])
        R = Renderer(m, ["#808080"])
        with R.ctx:
            ids = R.ids(self.cam)
        R.ctx.release()
        ok = ids >= 0
        self.ids = np.where(ok, self.fmap[np.maximum(ids, 0)], -1)
        yy, xx = np.mgrid[0:W, 0:W]
        rays = self.cam.rays(np.stack([xx[ok], yy[ok]], 1))
        f = self.ids[ok]; T = V[F[f]]
        nf = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nf /= np.maximum(np.linalg.norm(nf, axis=1, keepdims=True), 1e-12)
        t = ((T[:, 0] - eye) * nf).sum(1) / np.where(np.abs((rays * nf).sum(1)) < 1e-9, 1e-9, (rays * nf).sum(1))
        P = eye + rays * t[:, None]
        self.P = np.full((W, W, 3), np.nan); self.P[ok] = P
        self.H = np.full((W, W), np.nan); self.H[ok] = (P - c) @ n
        self.D = np.full((W, W), np.nan); self.D[ok] = (P - eye) @ d
        self.ok = ok

    def pix(self, X):
        q = self.cam.project(X); return q[:, 0], q[:, 1], q[:, 2]

    def visible_faces(self):
        return np.unique(self.ids[self.ids >= 0])

    def sample(self, img, X, order=1):
        px, py, _ = self.pix(X)
        return ndi.map_coordinates(img, [py, px], order=order, mode="nearest")

    def vfield(self, V, F, sdf, allow_f, tol=0.12):
        """per-vertex field (nan = invalid) from an image sdf: vertices of allowed faces seen in the map whose depth
        matches the map (within tol mm) get sdf at their pixel."""
        vis = np.zeros(len(F), bool); vis[self.visible_faces()] = True
        fsel = allow_f & vis[:len(allow_f)] if len(allow_f) == len(F) else allow_f
        vid = np.unique(F[fsel])
        px, py, z = self.pix(V[vid])
        inb = (px > 1) & (py > 1) & (px < self.W - 2) & (py < self.W - 2)
        Dn = np.full(len(vid), np.nan)
        Dn[inb] = ndi.map_coordinates(np.nan_to_num(self.D, nan=-1e9), [py[inb], px[inb]], order=0)
        # depth test against the nearest pixels (min over a 3x3 so silhouettes do not drop the rim)
        Dmin = ndi.minimum_filter(np.where(np.isnan(self.D), 1e9, self.D), 3)
        Dm = np.full(len(vid), np.nan); Dm[inb] = ndi.map_coordinates(Dmin, [py[inb], px[inb]], order=0)
        okv = inb & (z <= Dm + tol)
        s = np.full(len(V), np.nan)
        s[vid[okv]] = ndi.map_coordinates(sdf, [py[okv], px[okv]], order=1, mode="nearest")
        return s

    def apply(self, V, F, sdf, arrays, allow_f, tol=0.12):
        """cut along sdf = 0. returns V, F, arrays, inside (bool per face: all vertices valid and mean sdf < 0),
        valid (all vertices valid)."""
        s = self.vfield(V, F, sdf, allow_f, tol)
        V2, F2, arr2, n = cut.split(V, F, s, list(arrays) + [allow_f])
        allow2 = arr2[-1]; arr2 = arr2[:-1]
        s2 = np.full(len(V2), np.nan); s2[:len(V)] = s; s2[len(V):] = 0.0
        sv = s2[F2]; valid = np.isfinite(sv).all(1) & allow2
        inside = valid & (np.nanmean(np.where(np.isfinite(sv), sv, 0), 1) < 0)
        return V2, F2, arr2, inside, valid


def membrane(H, Mk, ds=1):
    """harmonic fill of H inside mask Mk (Dirichlet from the surround)."""
    h = H[::ds, ::ds].copy(); m = Mk[::ds, ::ds].copy(); m[0] = m[-1] = False; m[:, 0] = m[:, -1] = False
    h = np.where(np.isnan(h), np.nanmedian(h), h)
    idx = -np.ones(h.shape, int); n = int(m.sum()); idx[m] = np.arange(n)
    ys, xs = np.nonzero(m); rows = []; cols = []; vals = []; rhs = np.zeros(n)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        j = idx[ys + dy, xs + dx]; inside = j >= 0
        rows.append(np.arange(n)[inside]); cols.append(j[inside]); vals.append(-np.ones(inside.sum()))
        rhs[~inside] += h[ys + dy, xs + dx][~inside]
    rows.append(np.arange(n)); cols.append(np.arange(n)); vals.append(4 * np.ones(n))
    A = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n)).tocsr()
    out = h.copy(); out[m] = spsolve(A, rhs)
    if ds > 1:
        out = cv2.resize(out.astype(np.float32), H.shape[::-1], interpolation=cv2.INTER_LINEAR)
    return out


def biharm(H, Mk):
    """thin-plate (biharmonic) fill of H inside Mk: keeps the surround's curvature (convex forehead / neck)."""
    from skimage.restoration import inpaint_biharmonic
    h = np.where(np.isnan(H), np.nanmedian(H), H)
    return inpaint_biharmonic(h, Mk.astype(bool))


def sdf_of(mask, ppm, smooth_px=1.5):
    sd = ndi.distance_transform_edt(~mask) - ndi.distance_transform_edt(mask)
    return ndi.gaussian_filter(sd.astype(np.float32), smooth_px) / ppm


def crease(H, ppm, scale=0.05):
    """concavity (> 0 in a crease) at ~scale mm"""
    sm = cv2.GaussianBlur(np.nan_to_num(H, nan=float(np.nanmin(H))).astype(np.float64), (0, 0), max(scale * ppm, 0.6))
    lap = cv2.Laplacian(sm, cv2.CV_64F, ksize=3) * ppm * ppm / 4
    return lap


def vis(img, lo=None, hi=None):
    a = np.nan_to_num(img, nan=0.0)
    lo = np.nanpercentile(img, 2) if lo is None else lo; hi = np.nanpercentile(img, 98) if hi is None else hi
    return cv2.cvtColor(np.clip((a - lo) / max(hi - lo, 1e-9) * 255, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)


def contour(img, mask, col, th=1):
    cn, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(img, cn, -1, col, th); return img
