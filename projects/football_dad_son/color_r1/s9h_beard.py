"""color_r1 s9h: OWNER CIRCLE 2026-12-08 "Fix dad upper beard match to photo" (circled under the nose down to the chin).
Model had a chin goatee + a separate black dot under the lower lip; the art (approved/football_v1_aurasr4x.jpg) has
ONE piece: a soul patch starting right under the lower lip (~ middle third of the mouth wide), narrowing to a neck and
running into the chin goatee with no skin gap; no moustache (upper lip skin), lips skin.
Design in the dad's face frame (work/frames.json person1, intake; a = right, b = up from the eye midpoint), symmetric
about a = 0 (nose tip / mouth centre at a = 0, check6/beard_look0.png):
  lower-lip crease b = -15.8, mouth corners a = +-6.0, goatee top -18.2 (sides) .. -19.3 (centre), bottom -24.
  soul patch: top b = -16.05 (just under the crease, rounded corners r 0.5), half-width 2.6 at the top -> neck 1.0 at
  b -17.9 -> concave shoulders 1.8 / 2.8 / 4.0 / 5.2 at b -19.1 / -19.5 / -19.9 / -20.3, overlapping the goatee top on
  both sides (v1 flared to 3.2 at -19.8 only: vase shape, lopsided on the asymmetric goatee, a skin notch at
  (-1.8,-19.7), check6/beard_look1.png); union with the existing goatee.
Paint: dad (person 0) faces whose centroid projects inside the shape and lies on the FRONT surface (face-frame height
map, h >= front - 0.6 mm), never protected faces; then PROVEN C5 csmooth (smooth_line, sigma 0.4) on the black|skin
chains in the chin zone, so the new edge is a designed conforming cut.  Turned-frame npz in / out.
usage: s9h_beard.py in.npz out.npz [turn=-15]"""
import sys, json, time
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(0, "projects/football_dad_son/color_r1/face")
sys.path.insert(1, "projects/couple_gown_sherwani/color_r7"); sys.path.insert(2, "scripts")   # face/hmap first
import numpy as np, job, hmap, ffcam
import csmooth
from scipy import ndimage as ndi
t0 = time.time()
z = dict(np.load(sys.argv[1])); turn = float(sys.argv[3]) if len(sys.argv) > 3 else -15.0
c_, s_ = np.cos(np.radians(turn)), np.sin(np.radians(turn)); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); nf0 = len(F)
P = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
Vi = V @ Rz.T + np.array([0, 0, 1.0])                    # intake frame
o, eu, ev, en, _ = ffcam.frame("person1")
c = Vi[F].mean(1); q = c - o; ca, cb, ch = q @ eu, q @ ev, q @ en
# ---- designed shape (raster in a,b at 80 px/mm) ----
PPM = 80; A0, A1, B0, B1 = -8.0, 8.0, -22.0, -14.0
Wd, Hd = int((A1 - A0) * PPM), int((B1 - B0) * PPM)
AA, BB = np.meshgrid(A0 + (np.arange(Wd) + 0.5) / PPM, B1 - (np.arange(Hd) + 0.5) / PPM)
TOP, LOW = -16.05, -20.3
# art wedge (crop 20 px/mm): +-3 mm at the lip, neck +-1.1 mm, concave shoulders into the goatee top
bk = np.array([LOW, -19.9, -19.5, -19.1, -18.6, -17.9, -17.3, -16.6, TOP])
wk = np.array([5.2, 4.0, 2.8, 1.8, 1.25, 1.05, 1.5, 2.1, 2.4])   # v2 top 2.0/2.6 flared like ears (beard_look2.png): straight wedge now
w = np.interp(BB, bk, wk)
patch = (BB <= TOP) & (BB >= LOW) & (np.abs(AA) <= w)
sd = ndi.distance_transform_edt(~patch) - ndi.distance_transform_edt(patch)   # px, smooth the corners (r ~ 0.5 mm)
patch = ndi.gaussian_filter(sd.astype(float), 0.25 * PPM) < 0
patch &= (BB <= TOP)                                     # never above the crease


def inside(a, b):
    x = ((a - A0) * PPM).astype(int); y = ((B1 - b) * PPM).astype(int)
    ok = (x >= 0) & (y >= 0) & (x < Wd) & (y < Hd)
    out = np.zeros(len(a), bool); out[ok] = patch[y[ok], x[ok]]
    return out


near = (P == 0) & (np.linalg.norm(q, axis=1) < 30) & (cb < -12) & (cb > -26) & (np.abs(ca) < 10)
g = hmap.grid(Vi, F, near, o, eu, ev, en, ab=(0.0, -18.0), half=6.0, ppm=80)
hm = hmap.sample(np.where(np.isfinite(g["h"]), g["h"], -99), g, c, -99)
front = near & (ch >= hm - 0.6)
paint = front & inside(ca, cb) & ~prot & (L != job.BLACK)
T = Vi[F]; Ar = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
info = {"painted_faces": int(paint.sum()), "painted_mm2": round(float(Ar[paint].sum()), 3),
        "from": {job.NAMES[k] if hasattr(job, "NAMES") else str(k): round(float(Ar[paint & (L == k)].sum()), 3)
                 for k in np.unique(L[paint])}}
L[paint] = job.BLACK
# ---- C5 csmooth on the chin zone black|skin chains ----
d = dict(v=V, f=F, l=L, cap=z["cap"].astype(bool) if "cap" in z else np.zeros(nf0, bool), protect=prot,
         src=np.arange(nf0))
zone = near & (cb < -15.0) & (cb > -25.5) & (np.abs(ca) < 9.5)
d, inf = csmooth.smooth_line(d, zone, job.BLACK, job.SKIN, sigma=0.4, min_len=2.0, name="dad_beard", artefact=0.3,
                             speck=0.05)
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
