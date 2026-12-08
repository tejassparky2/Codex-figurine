"""color_r1 s9i (coordinator, after s9h): the strip of SCULPTED beard relief (hair strands) between the goatee top and
the smooth skin, both sides of the soul patch, was skin.  Black goes up to the top of the relief (C1/C5): per-face
roughness = angle between the face normal and the area-weighted mean normal within 0.6 mm; in the dad's face frame
(a, b) a 20 px/mm raster of rough front faces (dev > 18 deg; 25 caught only the lower half of the strip, beard_look4.png), closed 0.4 mm, the part connected to the black goatee,
holes filled, smoothed 0.3 mm; painted black on the front surface (never above b -16.3 = under the lip crease, never
protected faces); then C5 csmooth sigma 0.5 on the chin black|skin chain.  Soul patch + lips unchanged.
usage: s9i_relief.py in.npz out.npz [turn=-15]"""
import sys, json, time
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(0, "projects/football_dad_son/color_r1/face")
sys.path.insert(1, "projects/couple_gown_sherwani/color_r7"); sys.path.insert(2, "scripts")
import numpy as np, job, hmap, ffcam, csmooth
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
t0 = time.time()
z = dict(np.load(sys.argv[1])); turn = float(sys.argv[3]) if len(sys.argv) > 3 else -15.0
c_, s_ = np.cos(np.radians(turn)), np.sin(np.radians(turn)); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); nf0 = len(F)
P = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
Vi = V @ Rz.T + np.array([0, 0, 1.0])
o, eu, ev, en, _ = ffcam.frame("person1")
T = Vi[F]; c = T.mean(1); q = c - o; ca, cb, ch = q @ eu, q @ ev, q @ en
nr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); Ar = 0.5 * np.linalg.norm(nr, axis=1)
near = (P == 0) & (np.linalg.norm(q, axis=1) < 30) & (cb < -12) & (cb > -26) & (np.abs(ca) < 10)
idx = np.flatnonzero(near)
tr = cKDTree(c[idx]); nb = tr.query_ball_point(c[idx], 0.6)
mean = np.array([nr[idx[j]].sum(0) for j in nb]); mean /= np.maximum(np.linalg.norm(mean, axis=1, keepdims=True), 1e-12)
un = nr[idx] / np.maximum(np.linalg.norm(nr[idx], axis=1, keepdims=True), 1e-12)
dev = np.degrees(np.arccos(np.clip((un * mean).sum(1), -1, 1)))
g = hmap.grid(Vi, F, near, o, eu, ev, en, ab=(0.0, -18.0), half=6.0, ppm=80)
hm = hmap.sample(np.where(np.isfinite(g["h"]), g["h"], -99), g, c, -99)
front = near & (ch >= hm - 0.6)
PPM = 20; A0, A1, B0, B1 = -10.0, 10.0, -26.0, -14.0
Wd, Hd = int((A1 - A0) * PPM), int((B1 - B0) * PPM)
def px(a, b):
    return np.clip(((B1 - b) * PPM).astype(int), 0, Hd - 1), np.clip(((a - A0) * PPM).astype(int), 0, Wd - 1)
rough = np.zeros((Hd, Wd)); blk = np.zeros((Hd, Wd), bool)
fi = idx[front[idx]]; dv = dev[front[idx]]
y, x = px(ca[fi], cb[fi]); np.maximum.at(rough, (y, x), dv)
bf = fi[L[fi] == job.BLACK]; y2, x2 = px(ca[bf], cb[bf]); blk[y2, x2] = True
blk = ndi.binary_closing(blk, iterations=2)
rm = ndi.binary_closing(rough > 18, iterations=int(0.4 * PPM)) | blk
lab, n = ndi.label(rm); keep = np.isin(lab, np.unique(lab[blk & (lab > 0)]))
keep = ndi.binary_fill_holes(keep)
keep = ndi.gaussian_filter(keep.astype(float), 0.3 * PPM) > 0.5
AA, BB = np.meshgrid(A0 + (np.arange(Wd) + 0.5) / PPM, B1 - (np.arange(Hd) + 0.5) / PPM)
keep &= (BB <= -16.3) & ~((np.abs(AA) < 3.0) & (BB > -18.7)) & (np.abs(AA) <= 6.6)   # soul patch kept; |a| <= 6.6 = goatee outer ends at the chin corners (wider picked up jaw wisps at yaw +-35, coordinator)
yy, xx = px(ca, cb)
inside = keep[yy, xx] & (ca > A0) & (ca < A1) & (cb > B0) & (cb < B1)
paint = front & inside & ~prot & (L == job.SKIN)
info = {"painted_faces": int(paint.sum()), "painted_mm2": round(float(Ar[paint].sum()), 3),
        "b_range": [round(float(cb[paint].min()), 2), round(float(cb[paint].max()), 2)] if paint.any() else None}
L[paint] = job.BLACK
d = dict(v=V, f=F, l=L, cap=z["cap"].astype(bool) if "cap" in z else np.zeros(nf0, bool), protect=prot, src=np.arange(nf0))
zone = near & (cb < -15.0) & (cb > -25.5) & (np.abs(ca) < 9.5)
d, inf = csmooth.smooth_line(d, zone, job.BLACK, job.SKIN, sigma=0.5, min_len=2.0, name="dad_beard_relief", artefact=0.3, speck=0.05)
info["csmooth"] = {k: v for k, v in inf.items() if k != "chains"}
src = d["src"]
for k in list(z):
    if k not in ("v", "f", "l", "protect", "cap") and np.ndim(z[k]) >= 1 and len(z[k]) == nf0:
        z[k] = z[k][src]
z.update(v=d["v"].astype(np.float32), f=d["f"].astype(np.int32), l=d["l"].astype(np.uint8), protect=d["protect"])
if "cap" in z:
    z["cap"] = d["cap"]
np.savez(sys.argv[2], **z)
info["faces"] = int(len(d["f"])); info["seconds"] = round(time.time() - t0, 1)
print(json.dumps(info, default=str)); json.dump(info, open(sys.argv[2].replace(".npz", ".json"), "w"), indent=1, default=str)
