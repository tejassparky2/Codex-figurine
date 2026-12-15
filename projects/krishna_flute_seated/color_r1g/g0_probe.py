"""r1g probe: cleaned strand mask on the front grid, midline candidates, mouth corners, moustache halves."""
import sys, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r
from scipy import ndimage as ndi
from PIL import Image
PPM = 40
z, V, F, L = r.load("../color_r1e/work/krishna_r1e.npz"); SMf = np.load("../color_r1f/work/strand_map.npy")
C = V[F].mean(1); a, b, hh = r.abh(C)
keep = (np.abs(a) < 22) & (b > -30) & (b < 8) & (hh > -12)
g = r.hmap.grid(V, F, keep, r.O, r.EU, r.EV, r.EN, ab=(0.0, -9.0), half=17.0, ppm=PPM)
fid = g["fid"]; ok = fid >= 0; fi = np.maximum(fid, 0); Wp = g["W"]
Lim = np.where(ok, L[fi], -1); SMi = ok & SMf[fi]
Acol = np.nanmean(np.where(np.isfinite(g["a"]), g["a"], np.nan), 0); Brow = np.nanmean(np.where(np.isfinite(g["b"]), g["b"], np.nan), 1)
print("A0", Acol[0], "dA", Acol[1] - Acol[0], "B0", Brow[0], "dB", Brow[1] - Brow[0])
H = np.where(ok, g["h"], np.nan)
# nose tip: max h in b (-7, -2), |a| < 4
m = (np.abs(Acol)[None, :] < 4) & ((Brow[:, None] > -7) & (Brow[:, None] < -2))
Hn = np.where(m, H, -1e9); i, j = np.unravel_index(np.nanargmax(Hn), Hn.shape)
print("nose tip a,b", round(float(Acol[j]), 2), round(float(Brow[i]), 2))
# chin: max h in b (-24,-16) |a|<5
m = (np.abs(Acol)[None, :] < 5) & ((Brow[:, None] > -24) & (Brow[:, None] < -16))
Hn = np.where(m, H, -1e9); i2, j2 = np.unravel_index(np.nanargmax(Hn), Hn.shape)
print("chin a,b", round(float(Acol[j2]), 2), round(float(Brow[i2]), 2))
mc = 0.5 * (np.array(r.MI["mouth"]["left_uv"]) + np.array(r.MI["mouth"]["right_uv"])) * r.SC
print("MI mouth corners", (np.array(r.MI["mouth"]["left_uv"]) * r.SC).round(2), (np.array(r.MI["mouth"]["right_uv"]) * r.SC).round(2))
j0 = int(np.nanargmin(np.abs(Acol - mc[0]))); i0 = int(np.nanargmin(np.abs(Brow - (mc[1] - 1.0))))
lb, _ = ndi.label(Lim == r.SKIN); patch = lb == lb[i0, j0]
cols = np.flatnonzero(patch.any(0)); ca, cb = cols.min(), cols.max()
rca = np.flatnonzero(patch[:, ca]).mean(); rcb = np.flatnonzero(patch[:, cb]).mean()
print("lip patch corners a", round(float(Acol[ca]), 2), round(float(Acol[cb]), 2), "b", round(float(np.interp(rca, np.arange(Wp), Brow)), 2), round(float(np.interp(rcb, np.arange(Wp), Brow)), 2))
# lip top edge b per column, symmetric pairs around candidate mids
ytop = np.array([np.flatnonzero(patch[:, j]).min() if patch[:, j].any() else -1 for j in range(Wp)])
for mid in (float(Acol[j]), 0.535, float(mc[0])):
    pr = []
    for d in (1, 2, 3, 4, 5):
        jl = int(np.nanargmin(np.abs(Acol - (mid - d)))); jr = int(np.nanargmin(np.abs(Acol - (mid + d))))
        pr.append((d, round(float(Brow[ytop[jl]]) if ytop[jl] >= 0 else -99, 2), round(float(Brow[ytop[jr]]) if ytop[jr] >= 0 else -99, 2)))
    print("mid", round(mid, 2), "lip top b at mid-d / mid+d", pr)
np.savez("work/probe.npz", SMi=SMi, patch=patch, Lim=Lim, H=H, Acol=Acol, Brow=Brow)
img = np.where(SMi[..., None], np.array([60, 200, 200], np.uint8), np.where(ok[..., None], np.array([200, 200, 200], np.uint8), 0)).astype(np.uint8)
img[patch] = (240, 170, 150); img[Lim == r.BLACK] = (img[Lim == r.BLACK] * 0.6).astype(np.uint8)
Image.fromarray(img).save("check/probe.png")
