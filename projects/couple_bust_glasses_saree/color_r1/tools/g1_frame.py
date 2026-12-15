"""Glasses paint = the sculpted FRAME (clay decides the edge).  Front view along the groom's face normal (yaw 13.6),
80 px/mm, depth per pixel; the frame is a band that stands > RISE mm proud of what is around it:
relief = grey_closing(depth, disc R mm) - depth.  frame = relief > RISE (largest components), smoothed (SDF 0.05 mm).
  visible faces on the frame (pixel majority)                 -> black
  visible black faces in the lens holes (fill_holes(frame) - frame) not protected (designed eyes/lash) -> skin
usage: g1_frame.py IN.npz OUT.npz"""
import sys, math, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, rv
from scipy import ndimage as ndi
from PIL import Image
P = np.array([-16.4, -9.9, 100.5]); YAW, HALF, PPM = 13.6, 15.0, 60
R, RISE = 1.4, 0.45
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
prot = z.get("protect", np.zeros(len(F), bool)).astype(bool)
c = V[F].mean(1); m = np.linalg.norm(c - P, axis=1) < 22; fidx = np.flatnonzero(m)
rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
lk = rv.Look(V[vs], rm[F[m]], L[m]); W = int(2 * HALF * PPM)
ids, cam = lk.ids(P, HALF, YAW, 0, W); ok = ids >= 0
a = math.radians(YAW); d = np.array([math.sin(a), math.cos(a), 0.0])
dep = np.full(ids.shape, np.nan); dep[ok] = c[fidx][ids[ok]] @ d
far = np.nanmax(dep) + 5; dd = np.where(ok, dep, far)
k = int(R * PPM); yy, xx = np.mgrid[-k:k + 1, -k:k + 1]; disc = (xx ** 2 + yy ** 2) <= k * k
clo = ndi.grey_closing(dd, footprint=disc)
rel = np.where(ok, clo - dd, 0)
fr = (rel > RISE) & ok
lab, n = ndi.label(fr); sz = np.bincount(lab.ravel()); sz[0] = 0
keep = np.flatnonzero(sz > 0.15 * sz.max()); fr = np.isin(lab, keep)
sd = ndi.distance_transform_edt(~fr) - ndi.distance_transform_edt(fr); fr = ndi.gaussian_filter(sd, 0.05 * PPM) < 0
# the inner rims lie against the nose (no relief there): close each lens with a line between the frame ends read
# off the relief sheet (px at 60 px/mm) for the hole fill only; the line itself is NOT painted (texture + crease cut)
from PIL import ImageDraw
im = Image.new("L", (W, W), 0); dr = ImageDraw.Draw(im)
for a_, b_ in (((780, 970), (665, 1160)), ((1035, 970), (1135, 1180)), ((112, 740), (76, 846)), ((1745, 815), (1745, 935))):   # nose sides + hinge gaps
    dr.line([a_, b_], fill=1, width=int(0.9 * PPM))
ln = np.asarray(im).astype(bool)
# lens interiors = the components of ~(frame | lines) holding the lens seeds (fill_holes leaked at the image border)
lab2, n2 = ndi.label(~(fr | ln)); seeds = [(450, 960), (1350, 990)]
holes = np.isin(lab2, [lab2[y, x] for x, y in seeds if lab2[y, x] > 0])
print("lens components px", [int((lab2 == lab2[y, x]).sum()) for x, y in seeds], "border-touching", [bool(np.isin(lab2[y, x], np.r_[lab2[0], lab2[-1], lab2[:, 0], lab2[:, -1]])) for x, y in seeds])
holes &= ~fr & ~ndi.binary_dilation(ln, iterations=int(0.25 * PPM))
# only the upper face (frame zone): rows above the frame's lowest row + 0.3 mm
ys = np.nonzero(fr)[0]; ymax = ys.max() + int(0.3 * PPM)
zone = np.zeros_like(fr); zone[:ymax] = True
fi_all = fidx[ids[ok]]; tot = np.bincount(fi_all, minlength=len(F))
cf = np.bincount(fidx[ids[ok & fr]], minlength=len(F)); ch = np.bincount(fidx[ids[ok & holes]], minlength=len(F))
on_frame = (tot > 0) & (cf >= 0.5 * tot)
in_hole = (tot > 0) & (ch >= 0.5 * tot)
L0 = L.copy()
L[on_frame & (L == 0)] = 1
L[in_hole & (L == 1) & ~prot] = 0
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
z["l"] = L.astype(np.asarray(z["l"]).dtype); z["frame"] = on_frame
np.savez_compressed(sys.argv[2], **z)
info = {"frame_mm2_front": round(float(A[on_frame].sum()), 2), "skin_to_black_mm2": round(float(A[(L0 == 0) & (L == 1)].sum()), 3),
        "black_to_skin_mm2": round(float(A[(L0 == 1) & (L == 0)].sum()), 3)}
json.dump(info, open(sys.argv[2] + ".json", "w")); print(info)
vis = np.zeros((W, W, 3), np.uint8); vis[..., 0] = np.clip(rel / 1.5 * 255, 0, 255).astype(np.uint8); vis[fr] = (255, 255, 0); vis[holes] = (0, 90, 255)
Image.fromarray(vis).save(sys.argv[2].replace(".npz", "_frame.png"))
