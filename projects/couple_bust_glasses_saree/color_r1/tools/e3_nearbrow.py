"""GAP fix: face_features left the bride's near (her right) brow skin (the texture brow was found only on the far
side).  The brow is SCULPTED (hair-stroke band); black = that band, outline read off the grey clay in
e3brow_probe.jpg (camera yaw 50 at the brow, 80 px/mm, 800 px), smoothed at print resolution (SDF Gaussian 0.08 mm),
tail tapered.  Only visible skin faces become black; protect += brow.  usage: e3_nearbrow.py IN.npz OUT.npz"""
import sys, math, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, rv
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
P = np.array([8.3, -10.5, 93.6]); YAW, HALF, PPM = 50.0, 5.0, 80
TOP = [(127, 200), (200, 197), (307, 220), (427, 247), (533, 283), (627, 331), (673, 373)]
BOT = [(667, 393), (587, 367), (493, 333), (387, 304), (267, 287), (160, 280), (127, 262)]
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
c = V[F].mean(1); m = np.linalg.norm(c - P, axis=1) < 10; fidx = np.flatnonzero(m)
rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
lk = rv.Look(V[vs], rm[F[m]], L[m]); W = int(2 * HALF * PPM)
ids, cam = lk.ids(P, HALF, YAW, 0, W); ok = ids >= 0
im = Image.new("L", (W, W), 0); ImageDraw.Draw(im).polygon(TOP + BOT, fill=1); mk = np.asarray(im).astype(bool)
sd = ndi.distance_transform_edt(~mk) - ndi.distance_transform_edt(mk)
brow = ndi.gaussian_filter(sd, 0.08 * PPM) < 0
sel = ok & brow; fi = fidx[ids[sel]]
cnt = np.bincount(fi, minlength=len(F)); tot = np.bincount(fidx[ids[ok]], minlength=len(F))
take = (tot > 0) & (cnt >= 0.5 * tot) & (L == 0)
L0 = L.copy(); L[take] = 1
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
z["l"] = L.astype(np.asarray(z["l"]).dtype); z["protect"] = z.get("protect", np.zeros(len(F), bool)).astype(bool) | take
np.savez_compressed(sys.argv[2], **z)
info = {"brow_mm2": round(float(A[take].sum()), 3), "brow_len_px": int(np.ptp([p[0] for p in TOP]))}
json.dump(info, open(sys.argv[2] + ".json", "w")); print(info)
