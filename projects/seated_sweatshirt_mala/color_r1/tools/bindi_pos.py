"""Bindi position + size from the art (BRIEF: art/bust_v2_with_bindi.png, dot at (761,337) r 15 px on the 1254 px art).
The same dark-iris detector runs on the approved art and on a straight-front texture render of the mesh (yaw 0: the art
is the front view Tripo built from); a similarity transform through the two iris centres maps the art dot into the
render; its id-buffer pixel gives the 3D point on the forehead.  Radius = art radius x (render px / art px) x mm/px.
  bindi(V, F, rgb) -> dict(p, n, r_mm, ...)"""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0])
import numpy as np, job, rv
from PIL import Image
from skimage.color import rgb2lab

ART = job.JOBD / "approved/seated_sweatshirt_mala_bust_v2.png"
ART_IRIS_GUESS = [(671, 377), (805, 410)]
DOT = job.JOBD / "art/bust_v2_with_bindi.png"


def dark_centroid(img, x, y, rx=35, ry=25, lmax=32):
    w = img[y - ry:y + ry, x - rx:x + rx]; lab = rgb2lab(w); m = lab[..., 0] < lmax
    yy, xx = np.nonzero(m)
    return np.array([x - rx + xx.mean(), y - ry + yy.mean()]), int(m.sum())


def bindi(V, F, rgb):
    art = np.asarray(Image.open(ART).convert("RGB")).astype(float) / 255
    A = np.array([dark_centroid(art, x, y)[0] for x, y in ART_IRIS_GUESS])
    dot = np.asarray(Image.open(DOT).convert("RGB")).astype(float) / 255
    lab = rgb2lab(dot[300:380, 720:800]); m = (lab[..., 1] > 40) & (lab[..., 0] < 60)
    yy, xx = np.nonzero(m); D = np.array([720 + xx.mean(), 300 + yy.mean()]); r_art = float(np.sqrt(m.sum() / np.pi))
    h = job.head()
    lk = rv.Look(V, F, np.zeros(len(F)))
    W = 1400; half = 30.0; ctr = h["origin"] + np.array([0, 0, 2.0])
    img, cam = rv.tex_shot(lk, rgb, ctr, half, 0, 0, W, ss=1)
    img = np.asarray(img).astype(float) / 255
    with lk.R.ctx:
        ids = lk.R.ids(cam)
    B = []
    for e in ("eye_l", "eye_r"):
        q = cam.project(np.asarray(h[e]["iris"])[None])[0]
        B.append(dark_centroid(img, int(round(q[0])), int(round(q[1])), 40, 25, 35)[0])
    B = np.array(B)
    # similarity art -> render through the two irises
    za, zb = complex(*(A[1] - A[0])), complex(*(B[1] - B[0]))
    s = zb / za
    zd = complex(*(D - A[0])) * s
    pd = B[0] + np.array([zd.real, zd.imag])
    x, y = int(round(pd[0])), int(round(pd[1]))
    fid = int(ids[y, x])
    # exact hit: ray through the pixel onto the face plane
    o = np.asarray(cam.eye, float); d = cam.rays(np.array([[pd[0], pd[1]]]))[0]
    T = V[F[fid]]; nrm = np.cross(T[1] - T[0], T[2] - T[0]); nrm /= np.linalg.norm(nrm)
    lam = ((T[0] - o) @ nrm) / (d @ nrm); P = o + lam * d
    mm_px = cam.mm_per_px(float(cam.project(P[None])[0, 2]))
    r_mm = r_art * abs(s) * mm_px
    return {"p": P, "fid": fid, "r_mm": float(r_mm), "art_iris": A.tolist(), "render_iris": B.tolist(), "art_dot": D.tolist(),
            "r_art_px": r_art, "scale_render_per_art": abs(s), "mm_per_render_px": float(mm_px)}


if __name__ == "__main__":
    z = np.load(sys.argv[1]); print(bindi(z["v"].astype(float), z["f"].astype(np.int64), z["rgb"]))
