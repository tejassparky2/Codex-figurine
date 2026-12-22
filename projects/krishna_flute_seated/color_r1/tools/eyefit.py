"""Eye openings traced on the SCULPT (family eyemap idea, PROVEN C3): per eye, a sphere fitted to the eyeball
(seed = texture sclera/iris pixels inside a box round the intake iris, face frame), the opening = the visible surface
within TOL mm of that sphere, connected to the seed, in the face-frame image (PPM px/mm).
  fit(V, F, rgb) -> dict per eye: centre, radius, rms, mask (bool image), grid g (hmap), outline stats
  python tools/eyefit.py mesh.npz out.png     (mesh with v, f, rgb)"""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0])
import numpy as np, job, hmap
from scipy import ndimage as ndi
from skimage.color import rgb2lab

PPM = 80; HALF = 5.0; TOL = 0.10


def fit_sphere(X):
    A = np.c_[2 * X, np.ones(len(X))]; b = (X ** 2).sum(1)
    s = np.linalg.lstsq(A, b, rcond=None)[0]
    c = s[:3]
    return c, float(np.sqrt(max(s[3] + c @ c, 1e-9)))


def fit(V, F, rgb, keep=None):
    h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]
    keep = np.ones(len(F), bool) if keep is None else keep
    out = {}
    for e in ("eye_l", "eye_r"):
        iris = h[e]["iris"]; q = iris - o; ia, ib = q @ eu, q @ ev
        g = hmap.grid(V, F, keep, o, eu, ev, en, ab=(ia, ib), half=HALF, ppm=PPM)
        fid = g["fid"]; ok = fid >= 0
        lab = np.full(fid.shape + (3,), np.nan); lab[ok] = rgb2lab(rgb[fid[ok]][None].astype(float) / 255)[0]
        A2, B2, P = g["a"], g["b"], g["P"]
        box = ok & (np.abs(A2 - ia) < 4.8) & (np.abs(B2 - ib) < 2.0)
        C = np.hypot(lab[..., 1], lab[..., 2])
        sclera = box & (lab[..., 0] > 60) & (C < 16)
        dark = box & (lab[..., 0] < 38) & (np.hypot(A2 - ia, B2 - ib) < 1.3)
        seed = ndi.binary_erosion(sclera | dark, iterations=3)
        # krishna r1: the texture sclera is yellow (no L>60 C<16 pixels), so the seed was the iris alone and the fit
        # found the cornea bump (r 1.43 mm, opening 2.9 mm wide).  Seed = the intake eye outline (texture-traced, in
        # the same head frame), eroded 0.25 mm, minus the iris disc; the opening itself still comes from the SCULPT.
        from matplotlib.path import Path as _MP
        _ol = np.array(h[e]["outline_uv"], float) * job.s0()["scale"]
        _poly = _MP(_ol).contains_points(np.c_[A2.ravel(), B2.ravel()]).reshape(A2.shape) & ok
        # try 1 (whole outline as seed) caught the lash rows (sphere r 3.0, 'opening' = lids + lashes).  Try 2: seed =
        # the visible eyeball strip beside the sculpted iris (1.0-2.6 mm from the iris, |b - b_iris| < 0.45)
        seed = _poly & (np.hypot(A2 - ia, B2 - ib) > 1.0) & (np.hypot(A2 - ia, B2 - ib) < 2.6) & (np.abs(B2 - ib) < 0.45)
        X = P[seed]
        c, r = fit_sphere(X)
        for _ in range(4):
            d = np.linalg.norm(P - c, axis=2) - r
            on = box & (np.abs(d) < 0.08) & (np.hypot(A2 - ia, B2 - ib) < 3.0) & (np.hypot(A2 - ia, B2 - ib) > 1.0) & (np.abs(B2 - ib) < 0.6)
            c, r = fit_sphere(P[on])
        d = np.linalg.norm(P - c, axis=2) - r
        # krishna r1, tries 1-3 FAILED (sphere fits caught the lash rows / the sculpted iris rings: widths 2.9, 5.8,
        # 0.7 mm vs ~6 mm on the clay).  Try 4: the opening = the texture's low-chroma eye (white sclera + grey iris,
        # C < 22, L > 35), which sits exactly between the sculpted lash rows here (check/eye_tex.png vs eye_measure.png)
        m = box & (C < 22) & ((lab[..., 0] > 35) | (np.hypot(A2 - ia, B2 - ib) < 1.0))
        m = ndi.binary_closing(m, iterations=6)
        m = ndi.binary_opening(m, iterations=2)
        lb, nl = ndi.label(m)
        seed = np.hypot(A2 - ia, B2 - ib) < 0.6
        hit = np.unique(lb[seed & m]); hit = hit[hit > 0]
        if len(hit):
            sizes = ndi.sum(np.ones_like(lb), lb, hit); m = lb == hit[np.argmax(sizes)]
        m = ndi.binary_closing(m, iterations=4); m = ndi.binary_fill_holes(m)
        rms = float(np.sqrt(np.mean(d[on] ** 2)))
        cols = np.flatnonzero(m.any(0))
        aa = A2[0, cols] if A2.shape else None
        top = np.array([B2[np.flatnonzero(m[:, j]), j].max() for j in cols])
        bot = np.array([B2[np.flatnonzero(m[:, j]), j].min() for j in cols])
        acol = np.array([A2[np.flatnonzero(m[:, j])[0], j] for j in cols])
        out[e] = {"g": g, "centre": c, "radius": r, "rms": rms, "mask": m, "iris_ab": (ia, ib), "a": acol, "top": top, "bot": bot,
                  "width": float(acol.max() - acol.min()), "open_max": float((top - bot).max())}
    return out


if __name__ == "__main__":
    from PIL import Image
    z = np.load(sys.argv[1])
    res = fit(z["v"].astype(float), z["f"].astype(np.int64), z["rgb"])
    V = z["v"].astype(float); F = z["f"].astype(np.int64)
    h = job.head()
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True)
    Ld = (-0.3 * h["right"] + 0.5 * h["up"] + 1.0 * h["normal"]); Ld /= np.linalg.norm(Ld)
    ims = []
    for e in ("eye_l", "eye_r"):
        r = res[e]; g = r["g"]; fid = g["fid"]; ok = fid >= 0
        sh = np.zeros(fid.shape); sh[ok] = np.abs(n[fid[ok]] @ Ld)
        im = np.full(fid.shape + (3,), 245, np.uint8); im[ok] = (40 + 200 * sh[ok, None]).astype(np.uint8)
        edge = r["mask"] & ~ndi.binary_erosion(r["mask"])
        im[edge] = [255, 0, 0]
        t = np.full(fid.shape + (3,), 245, np.uint8); t[ok] = z["rgb"][fid[ok]]; t[edge] = [0, 255, 0]
        ims += [im, t]
        print(e, {k: (np.round(v, 3).tolist() if isinstance(v, np.ndarray) and v.size < 5 else v)
                  for k, v in r.items() if k in ("centre", "radius", "rms", "width", "open_max", "iris_ab")})
    Image.fromarray(np.concatenate([np.concatenate(ims[:2], 1), np.concatenate(ims[2:], 1)], 0)).save(sys.argv[2])
