"""l1_corners.py MESH.npz OUT.jpg [PPM=300] : r8l, the four eye corners at high zoom in the face frame.
Per corner three panels: clay (lit from above-left) | paint | clay with height contours every 0.05 mm + the f3 DESIGNED almond (green) and
lash band (red) outlines + the traced clay walls (yellow: upper-lid wall n.up < -WALL, cyan: lower-lid wall n.up > WALL).
Corners: lO / lI = her right eye outer / inner, rI / rO = her left eye inner / outer (f3_eyes.EYES)."""
import sys, os
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
import importlib.util
sp_ = importlib.util.spec_from_file_location("f3", os.path.join(HERE, "f3_eyes.py")); f3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(f3)
PPM = int(sys.argv[3]) if len(sys.argv) > 3 else 300; WALL = float(os.environ.get("WALL", 0.35)); HALF = float(os.environ.get("HALF", 0.9))
PAL = np.array(f3.PAL, float)
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
o, eu, ev, en = fgrid.frame(); C = V[F].mean(1); keep = np.linalg.norm(C - o, axis=1) < 16
N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-30)
CORN = {"lO": f3.EYES["l"]["outer"], "lI": f3.EYES["l"]["inner"], "rI": f3.EYES["r"]["inner"], "rO": f3.EYES["r"]["outer"]}
rows = []
for nm, (ca, cb) in CORN.items():
    a0, a1, b0, b1 = ca - HALF, ca + HALF, cb - 0.6, cb + 0.7
    g = fgrid.grid(V, F, keep, o, eu, ev, en, a0, a1, b0, b1, PPM); fid = g["fid"]; ok = fid >= 0; f = np.clip(fid, 0, None)
    info = {}; D, R = f3.design_all(g["a"], g["b"], info); d_ = D[nm[0]]
    clay = fgrid.shade(V, F, g); paint = fgrid.shade(V, F, g, L, PAL)
    nup = np.where(ok, N[f] @ ev, 0)
    c3 = clay.copy(); h = np.where(ok, g["h"], np.nan); hs = np.nan_to_num(h, nan=np.nanmin(h))
    lev = np.floor(hs / 0.05); cont = np.zeros(h.shape, bool); cont[:, 1:] |= lev[:, 1:] != lev[:, :-1]; cont[1:] |= lev[1:] != lev[:-1]
    c3[cont] = (90, 90, 90)
    c3[ok & (nup < -WALL)] = (0.5 * c3[ok & (nup < -WALL)] + 0.5 * np.array([255, 220, 0])).astype(np.uint8)
    c3[ok & (nup > WALL)] = (0.5 * c3[ok & (nup > WALL)] + 0.5 * np.array([0, 220, 255])).astype(np.uint8)
    for m, col in ((d_["alm"], (0, 170, 0)), (d_["lash"], (220, 0, 0))):
        e = np.zeros(m.shape, bool); e[:, 1:] |= m[:, 1:] != m[:, :-1]; e[1:] |= m[1:] != m[:-1]
        for im in (c3, paint): im[e] = col
    ims = []
    for im in (clay, paint, c3):
        im = fgrid.gridlines(im, g, 0.25); x = int((ca - a0) * PPM); y = int((b1 - cb) * PPM); cv2.circle(im, (x, y), 4, (255, 0, 255), -1)
        cv2.putText(im, nm, (6, im.shape[0] - 8), 0, .7, (255, 0, 0), 2); ims.append(im)
    rows.append(np.hstack(ims))
cv2.imwrite(sys.argv[2], np.vstack(rows)[..., ::-1], [1, 90]); print(sys.argv[2])
