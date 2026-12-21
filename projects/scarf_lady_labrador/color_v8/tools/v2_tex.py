"""v2_tex.py: per-face texture (mean of vertex rgb) -> nearest palette colour in Lab (art colours, not spool hexes). work/tex.npz"""
import numpy as np
from skimage.color import rgb2lab
J = "C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador/"
n = np.load(J + "color_v8/work/t1.npz")
f = n["f"]; rgb = n["rgb"].astype(float)[f].mean(1)
Lab = rgb2lab(rgb[None] / 255)[0]
# label order skin,black,white,blue,yellow,grey,cream,pink ; reference ART colours (README spools table + skin sample)
ART = {0: [(225, 180, 150), (200, 150, 120)], 1: [(47, 42, 39), (61, 57, 56), (36, 33, 40), (20, 20, 20)], 2: [(245, 245, 240)],
       3: [(33, 93, 118), (20, 50, 120), (30, 60, 140)], 4: [(253, 192, 47), (254, 202, 97)], 5: [(139, 145, 147)],
       6: [(244, 207, 161), (242, 213, 179), (253, 224, 194)], 7: [(179, 102, 90), (220, 120, 130)]}
cent = []; lab_of = []
for k, cs in ART.items():
    for c in cs: cent.append(rgb2lab(np.array([[c]], float) / 255)[0, 0]); lab_of.append(k)
cent = np.array(cent); lab_of = np.array(lab_of)
D = np.linalg.norm(Lab[:, None, :] - cent[None], axis=2)
best = D.argmin(1); lt = lab_of[best]; dmin = D.min(1)
D2 = np.sort(np.array([D[:, lab_of == k].min(1) for k in range(8)]).T, axis=1)
conf = D2[:, 1] - D2[:, 0]
print(np.bincount(lt, minlength=8)); print("conf median", np.median(conf))
np.savez(J + "color_v8/work/tex.npz", v=n["v"], f=f, l=lt.astype(np.int16), conf=conf.astype(np.float32), dmin=dmin.astype(np.float32))
