import sys; sys.path.insert(0, '.')
import numpy as np, job, json
sys.path.insert(0, 'tools')
import hmap
from skimage.color import rgb2lab
z = job.load("cs.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); par = z["parent"]
rgb = job.load("base.npz")["rgb"][par]
h = job.head(); sc = job.s0()["scale"]
mo = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]["mouth"]
mL = np.array(mo["left_uv"]) * sc; mR = np.array(mo["right_uv"]) * sc; mc = 0.5 * (mL + mR)
print("mouth L R", mL, mR)
g = hmap.grid(V, F, np.ones(len(F), bool), h["origin"], h["right"], h["up"], h["normal"], ab=(mc[0], mc[1] + 1.5), half=12.5, ppm=10)
fid = g["fid"]; A, B = g["a"], g["b"]
lab = np.full(fid.shape + (3,), np.nan); ok = fid >= 0; lab[ok] = rgb2lab(rgb[fid[ok]][None].astype(float) / 255)[0]
# vertical profile through mouth centre and at +-4 mm
for da in (0, -3, 3):
    j = int(np.argmin(np.abs(A[0] - (mc[0] + da))))
    print("col a=", round(A[0, j], 2))
    for i in range(0, A.shape[0], 4):
        print("  b=%.1f L=%.0f a=%.0f b=%.0f" % (B[i, j], *lab[i, j]))
