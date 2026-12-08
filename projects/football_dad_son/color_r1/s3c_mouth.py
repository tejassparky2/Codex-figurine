"""color_r1 s3c: boy's mouth = ONE white crescent from every side (review item 4, second pass).
Found 2026-12-08 on the final mesh: (a) at yaw +-35 / +-60 the crescent outline was lumpy where the cavity behind the
lips (teeth roots, gums) sat outside the s3 cavity rule (crescent SDF < 0.7 mm) and stayed skin; (b) white flecks and
an orange fleck just outside the viewer's-right corner.  Rules, in the s3 mouth frame (origin (27.5,-30,126), a = +x,
b = +z, h toward the viewer; front height map at 80 px/mm):
  - HIDDEN from the front (h < front - 0.3 mm), deeper than -8 mm, within 2.2 mm of the crescent -> WHITE + protect;
  - VISIBLE from the front, outside the crescent (SDF > 0.05 mm), white or orange, within 3 mm -> SKIN;
  - any ORANGE within 3.5 mm of the crescent -> SKIN.
usage: s3c_mouth.py in.npz out.npz   (intake frame, before the soles cut)"""
import sys, json, time
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(0, "projects/football_dad_son/color_r1/face")
sys.path.insert(0, "scripts")
import numpy as np, job, hmap
from scipy import ndimage as ndi

t0 = time.time()
PPM = 100
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
prot = z["protect"].astype(bool).copy()
o = np.array([27.5, -30.0, 126.0]); eu = np.array([1.0, 0, 0]); ev = np.array([0, 0, 1.0]); en = np.array([0, -1.0, 0])
a0, a1, b0, b1 = -6.0, 6.0, -4.0, 4.0
Wd, Hd = int((a1 - a0) * PPM), int((b1 - b0) * PPM)
A2, B2 = np.meshgrid(a0 + (np.arange(Wd) + 0.5) / PPM, b1 - (np.arange(Hd) + 0.5) / PPM)
la, ra_, cbm = -4.56, 3.69, 0.75                                   # the s3 crescent, unchanged
prof = lambda t, p: np.clip(4 * t * (1 - t), 0, 1) ** p              # noqa
t = (A2 - la) / (ra_ - la)
cres = (t > 0) & (t < 1) & (B2 < cbm + 0.90 * prof(t, 0.35)) & (B2 > cbm - 2.30 * prof(t, 0.6))
Sc = (ndi.distance_transform_edt(~cres) - ndi.distance_transform_edt(cres)) / PPM
Sc = ndi.gaussian_filter(Sc, 0.04 * PPM)


def sample(a, b, fill=9.0):
    x = (a - a0) * PPM - 0.5; y = (b1 - b) * PPM - 0.5
    ok = (x >= 0) & (y >= 0) & (x < Wd - 1) & (y < Hd - 1)
    out = np.full(len(a), fill); out[ok] = ndi.map_coordinates(Sc, [y[ok], x[ok]], order=1)
    return out


c = V[F].mean(1); q = c - o; ca, cb, ch = q @ eu, q @ ev, q @ en
near = np.linalg.norm(q, axis=1) < 12
g = hmap.grid(V, F, near, o, eu, ev, en, ab=(0.0, 0.0), half=6.0, ppm=80)
hm = hmap.sample(np.where(np.isfinite(g["h"]), g["h"], -99), g, c, -99)
s = sample(ca, cb)
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
hidden = near & (ch < hm - 0.3) & (ch > -8.0)
cav = hidden & (s < 2.2) & (L != job.WHITE)
front = near & ~hidden & (s > 0.05) & (s < 3.0) & np.isin(L, [job.WHITE, job.ORANGE])
orng = near & (s < 3.5) & (L == job.ORANGE)
info = {"cavity_to_white": {"faces": int(cav.sum()), "mm2": round(float(A[cav].sum()), 3),
                            "from": {int(k): round(float(A[cav & (L == k)].sum()), 3) for k in np.unique(L[cav])}},
        "front_outside_to_skin": {"faces": int(front.sum()), "mm2": round(float(A[front].sum()), 3)},
        "orange_to_skin": {"faces": int(orng.sum()), "mm2": round(float(A[orng].sum()), 3)}}
L[cav] = job.WHITE; prot[cav] = True
L[front | orng] = job.SKIN; prot[front | orng] = True
z.update(l=L.astype(np.uint8), protect=prot)
np.savez(sys.argv[2], **z)
info["seconds"] = round(time.time() - t0, 1)
print(json.dumps(info, indent=1)); json.dump(info, open(sys.argv[2].replace(".npz", ".json"), "w"), indent=1)
