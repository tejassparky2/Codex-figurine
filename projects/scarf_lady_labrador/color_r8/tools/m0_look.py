"""m0_look.py MESH.npz OUT.jpg cx,cy,cz half ppm yaw[,elev] ... : r8m, clay looks in WORLD cameras (the owner's yaw 0 / L35) for tracing an
opening edge that the face frame cannot see.  Per view a row: clay lit (light from above-front) | paint | recess (grey closing of the view height,
0.5 mm, minus the height; dark = creases / folds) with label outlines.  Grid 0.1 mm (0.5 mm darker), (0,0) = the view centre, u right, v up."""
import sys
import numpy as np, cv2
from pathlib import Path
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD  # noqa
PAL = np.array([(230, 186, 168), (28, 28, 32), (244, 244, 242), (1, 56, 123), (255, 204, 51), (140, 151, 157), (215, 202, 171), (241, 179, 192)], float)
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int)
c = np.array([float(t) for t in sys.argv[3].split(",")]); hw = float(sys.argv[4]); ppm = int(sys.argv[5])
N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-30)
E = RD.EmbreeIds(V, F); rows = []
for vw in sys.argv[6:]:
    p = [float(t) for t in vw.split(",")]; yaw, el = p[0], (p[1] if len(p) > 1 else 0.0)
    ids, fr = RD.ortho(E, None, RD.view_dir(yaw, el), c, hw, hw, ppm)
    ok = ids >= 0; f = np.clip(ids, 0, None); Hh, Ww = ids.shape
    gx, gy = np.meshgrid((np.arange(Ww) + 0.5) / ppm - hw, hw - (np.arange(Hh) + 0.5) / ppm)
    org = c + gx[..., None] * fr["s"] + gy[..., None] * fr["u"] - fr["d"] * 1000.0; nf = N[f]; dn = nf @ fr["d"]
    tt = (((V[F[f, 0]] - org) * nf).sum(-1)) / np.where(np.abs(dn) > 1e-9, dn, 1e-9); hit = org + tt[..., None] * fr["d"]
    d = fr["d"]; ld = -d * 0.75 + fr["u"] * 0.55 - fr["s"] * 0.2; ld /= np.linalg.norm(ld)
    k = np.where(ok, 0.3 + 0.7 * np.clip(N[f] @ ld, 0, 1), 1.0)
    clay = np.repeat((200 * k)[..., None], 3, 2); paint = np.where(ok[..., None], PAL[L[f]] * k[..., None], 255)
    h = np.where(ok, -((hit - c) @ d), np.nan); h = np.nan_to_num(h, nan=np.nanmin(h)); kk = int(0.5 * ppm) | 1
    rec = ndi.grey_closing(h, size=(kk, kk)) - h; rimg = np.repeat((255 * (1 - np.clip(rec / 0.25, 0, 1)))[..., None], 3, 2)
    lab = np.where(ok, L[f], -1); e = np.zeros(lab.shape, bool); e[:, 1:] |= lab[:, 1:] != lab[:, :-1]; e[1:] |= lab[1:] != lab[:-1]
    ims = []
    for im in (clay, paint, rimg):
        im = np.clip(im, 0, 255).astype(np.uint8).copy()
        if im is not paint: im[e] = (255, 0, 0)
        n = int(round(2 * hw * ppm))
        for t in np.arange(-np.floor(hw / 0.1) * 0.1, hw, 0.1):
            x = int((t + hw) * ppm); y = int((hw - t) * ppm); major = abs(t / 0.5 - round(t / 0.5)) < 1e-6
            col = (0, 110, 0) if major else (170, 210, 170); cv2.line(im, (x, 0), (x, n), col, 1); cv2.line(im, (0, y), (n, y), col, 1)
            if major: cv2.putText(im, f"{t:.1f}", (x + 2, 12), 0, .4, (200, 0, 0), 1); cv2.putText(im, f"{t:.1f}", (2, y - 2), 0, .4, (200, 0, 0), 1)
        cv2.putText(im, f"yaw {yaw:g} el {el:g}", (8, n - 8), 0, .5, (0, 0, 200), 1); ims.append(im)
    rows.append(np.hstack(ims))
cv2.imwrite(sys.argv[2], np.vstack(rows)[..., ::-1], [1, 92]); print(sys.argv[2])
