"""fgrid.py: face-frame height map for the scarf lady (port of couple_green_saree/color_r1/face/hmap.py on the CPU: embree ortho rays
along -normal).  grid(...) -> dict(a, b, h, fid, ...) per pixel; sample(img, g, P) = bilinear sample at 3-D points; look(...) = clay image."""
import sys, json
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD  # noqa: E402
FR = Path(__file__).resolve().parents[1] / "work" / "frame_r8.json"


def frame(path=FR):
    f = json.load(open(path))["her"]
    return tuple(np.asarray(f[k], float) for k in ("origin", "right", "up", "normal"))


def grid(V, F, keep, o, eu, ev, en, a0, a1, b0, b1, ppm=80):
    W = int(round((a1 - a0) * ppm)); H = int(round((b1 - b0) * ppm))
    A = a0 + (np.arange(W) + 0.5) / ppm; B = b1 - (np.arange(H) + 0.5) / ppm
    AA, BB = np.meshgrid(A, B)
    sub = np.flatnonzero(keep)
    Vq = V - o; pa, pb = (Vq @ eu)[F[sub]], (Vq @ ev)[F[sub]]
    sub = sub[(pa.max(1) >= a0 - .05) & (pa.min(1) <= a1 + .05) & (pb.max(1) >= b0 - .05) & (pb.min(1) <= b1 + .05)]
    org = o + AA.reshape(-1, 1) * eu + BB.reshape(-1, 1) * ev + en * 50.0
    sc = RD._scene(np.asarray(V, np.float32)[F[sub]])
    E = RD.EmbreeIds.__new__(RD.EmbreeIds); E._full = sc
    prim, dist = E.cast(org, np.repeat(-en[None], len(org), 0))
    fid = np.where(prim >= 0, sub[np.clip(prim, 0, None)], -1).reshape(H, W)
    h = np.where(prim >= 0, 50.0 - dist, np.nan).reshape(H, W)
    return dict(a=AA, b=BB, h=h, fid=fid, ppm=ppm, a0=a0, b1=b1, W=W, H=H, o=o, eu=eu, ev=ev, en=en)


def to_px(g, P):
    q = P - g["o"]; return (q @ g["eu"] - g["a0"]) * g["ppm"] - 0.5, (g["b1"] - q @ g["ev"]) * g["ppm"] - 0.5


def sample(img, g, P, fill=np.nan):
    x, y = to_px(g, P); H, W = img.shape[:2]
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = x - x0; fy = y - y0
    out = np.full(len(P), fill, float); ok = (x0 >= 0) & (y0 >= 0) & (x0 < W - 1) & (y0 < H - 1)
    x0, y0, fx, fy = x0[ok], y0[ok], fx[ok], fy[ok]
    out[ok] = (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)
    return out


def shade(V, F, g, L=None, pal=None):
    ok = g["fid"] >= 0; f = g["fid"][ok]
    n = np.cross(V[F[f, 1]] - V[F[f, 0]], V[F[f, 2]] - V[F[f, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    ld = g["en"] * 0.8 + g["ev"] * 0.45 - g["eu"] * 0.25; ld /= np.linalg.norm(ld)
    k = 0.35 + 0.65 * np.clip(n @ ld, 0, 1)
    img = np.full(g["fid"].shape + (3,), 255.0)
    col = np.full((len(f), 3), 200.0) if L is None else np.asarray(pal, float)[L[f]]
    img[ok] = col * k[:, None]
    return np.clip(img, 0, 255).astype(np.uint8)


def gridlines(img, g, step=0.5, col=(0, 140, 0)):
    import cv2
    img = img.copy(); ppm = g["ppm"]
    for t in np.arange(np.ceil(g["a"][0, 0] / step) * step, g["a"][0, -1], step):
        x = int((t - g["a0"]) * ppm); c = col if abs(t - round(t)) < 1e-6 else (150, 200, 150); cv2.line(img, (x, 0), (x, img.shape[0]), c, 1)
        if abs(t - round(t)) < 1e-6: cv2.putText(img, f"{t:.0f}", (x + 2, 12), 0, .4, (200, 0, 0), 1)
    for t in np.arange(np.ceil(g["b"][-1, 0] / step) * step, g["b"][0, 0], step):
        y = int((g["b1"] - t) * ppm); c = col if abs(t - round(t)) < 1e-6 else (150, 200, 150); cv2.line(img, (0, y), (img.shape[1], y), c, 1)
        if abs(t - round(t)) < 1e-6: cv2.putText(img, f"{t:.0f}", (2, y - 2), 0, .4, (200, 0, 0), 1)
    return img
