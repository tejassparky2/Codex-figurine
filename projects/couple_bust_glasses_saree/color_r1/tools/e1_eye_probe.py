"""Probe: the bride's near (her right) eye seen straight on: grey clay + depth relief + current paint, 80 px/mm.
usage: e1_eye_probe.py IN.npz OUT_PREFIX X Y Z [yaw elev half]"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, rv
from scipy import ndimage as ndi
from PIL import Image
z = np.load(sys.argv[1]); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"]
P = np.array([float(a) for a in sys.argv[3:6]])
yaw = float(sys.argv[6]) if len(sys.argv) > 6 else 50; elev = float(sys.argv[7]) if len(sys.argv) > 7 else 0
half = float(sys.argv[8]) if len(sys.argv) > 8 else 4.0
c = V[F].mean(1); m = np.linalg.norm(c - P, axis=1) < 9
rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs)); fidx = np.flatnonzero(m)
lk = rv.Look(V[vs], rm[F[m]], L[m])
W = int(2 * half * 80)
ids, cam = lk.ids(P, half, yaw, elev, W)
a = math.radians(yaw); e = math.radians(elev); d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)])
cm = c[fidx]
dep = np.full(ids.shape, np.nan); ok = ids >= 0; dep[ok] = cm[ids[ok]] @ d
fill = np.where(ok, dep, np.nanmean(dep))
rel = fill - ndi.gaussian_filter(fill, 0.5 * 80)
grey, _ = lk.shot(P, half, yaw, elev, W, mode="grey"); lit, _ = lk.shot(P, half, yaw, elev, W, mode="lit")
r = np.clip(rel / 0.25 * 127 + 128, 0, 255).astype(np.uint8)
out = Image.new("RGB", (W * 3, W)); out.paste(grey.convert("RGB"), (0, 0)); out.paste(Image.fromarray(r).convert("RGB"), (W, 0)); out.paste(lit.convert("RGB"), (2 * W, 0))
out.save(sys.argv[2] + "_probe.jpg", quality=90)
np.savez_compressed(sys.argv[2] + "_probe.npz", ids=ids, fidx=fidx, rel=rel, dep=dep)
print("wrote", sys.argv[2] + "_probe.jpg", W)
