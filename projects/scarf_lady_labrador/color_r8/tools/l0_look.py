"""l0_look.py MESH.npz OUT.jpg [PPM=120] : r8l, look at each eye's clay opening vs the paint in the face frame (frame_r8.json).
Per eye (her right = l, her left = r) four panels: clay shade | paint shade | residual to the fitted eyeball sphere (t10_disc disc.json;
blue = below the ball, red = above it, label outlines drawn) | candidate pixels: SKIN on the eyeball (|resid| < TOL, normal within
~37 deg of the radial direction) in magenta, WHITE off the eyeball (resid > 0.15) in cyan.  Grid 0.5 mm, f3 corners as yellow dots."""
import sys, os, json
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
PPM = int(sys.argv[3]) if len(sys.argv) > 3 else 120
DISC = os.environ.get("DISC", os.path.join(HERE, "..", "look", "disc_r8d_f0.5", "disc.json")); dj = json.load(open(DISC))
TOL = float(os.environ.get("TOL", 0.10))
EYES = {"l": ((-2.18, -0.35), (-6.77, -0.45)), "r": ((4.40, -0.03), (9.05, 0.38))}
WINS = {"l": (-7.8, -1.4, -1.5, 1.3), "r": (3.6, 9.9, -1.0, 1.9)}
PAL = np.array([(230, 186, 168), (28, 28, 32), (244, 244, 242), (1, 56, 123), (255, 204, 51), (140, 151, 157), (215, 202, 171), (241, 179, 192)], float)
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
o, eu, ev, en = fgrid.frame(); C = V[F].mean(1); keep = np.linalg.norm(C - o, axis=1) < 16
N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-30)
rows = []
for s, (a0, a1, b0, b1) in WINS.items():
    g = fgrid.grid(V, F, keep, o, eu, ev, en, a0, a1, b0, b1, PPM); fid = g["fid"]; ok = fid >= 0; f = np.clip(fid, 0, None)
    P = o + g["a"][..., None] * eu + g["b"][..., None] * ev + np.where(ok, g["h"], 0)[..., None] * en
    sc = np.array(dj[s]["sphere_c"]); sr = dj[s]["sphere_r"]; rad = P - sc; dist = np.linalg.norm(rad, axis=2); res = dist - sr
    cosn = (N[f] * rad).sum(2) / np.maximum(dist, 1e-9)
    lab = np.where(ok, L[f], -1)
    clay = fgrid.shade(V, F, g); paint = fgrid.shade(V, F, g, L, PAL)
    rv = np.clip(res / 0.4, -1, 1); rimg = np.full(res.shape + (3,), 255.0)
    rimg[..., 0] = np.where(rv > 0, 255, 255 * (1 + rv)); rimg[..., 1] = 255 * (1 - np.abs(rv)); rimg[..., 2] = np.where(rv < 0, 255, 255 * (1 - rv))
    rimg = rimg.astype(np.uint8)
    edge = np.zeros(lab.shape, bool); edge[:, 1:] |= lab[:, 1:] != lab[:, :-1]; edge[1:] |= lab[1:] != lab[:-1]
    rimg[edge] = 0
    ball = ok & (res > -0.5) & (res < TOL) & (cosn > 0.8)
    cand = paint.copy(); cand[ball & (lab == 0)] = (255, 0, 255); cand[(lab == 2) & (res > 0.15)] = (0, 255, 255)
    cand = (0.55 * cand + 0.45 * clay).astype(np.uint8); cand[ball & (lab == 0)] = (255, 0, 255)
    ims = []
    for im in (clay, paint, rimg, cand):
        im = fgrid.gridlines(im, g, 0.5)
        for (ca, cb) in EYES[s]:
            x = int((ca - a0) * PPM); y = int((b1 - cb) * PPM); cv2.circle(im, (x, y), 4, (255, 220, 0), -1)
        ims.append(im)
    top = np.hstack(ims[:2]); bot = np.hstack(ims[2:]); rows.append(np.vstack([top, bot]))
    print(s, "skin on eyeball px", int((ball & (lab == 0)).sum()), "mm2", round((ball & (lab == 0)).sum() / PPM ** 2, 4),
          "white off ball px", int(((lab == 2) & (res > 0.15)).sum()))
w = max(r.shape[1] for r in rows); rows = [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0)), constant_values=255) for r in rows]
cv2.imwrite(sys.argv[2], np.vstack(rows)[..., ::-1], [1, 92]); print(sys.argv[2])
