"""t0_tex.py: per-face Tripo texture -> nearest ART colour (Lab) per label (skin,black,white,grey,shirt,jeans,red). work/tex.npz (v,f,l,frgb)"""
import numpy as np
from skimage.color import rgb2lab
J = "C:/Users/tejas/Documents/figurines/projects/camera_man_150/"
z = np.load(J + "intake/mesh.npz"); f = z["f"]; rgb = z["rgb"].astype(float)[f].mean(1)
Lab = rgb2lab(rgb[None] / 255)[0]
ART = {0: [(205, 140, 100), (180, 120, 85), (150, 95, 70), (225, 165, 125)], 1: [(25, 25, 28), (45, 45, 48)], 2: [(240, 240, 240)],
       3: [(170, 170, 170), (130, 130, 135), (200, 200, 200), (100, 100, 105)], 4: [(25, 30, 60), (35, 40, 75)],
       5: [(45, 70, 110), (60, 85, 125), (75, 100, 140)], 6: [(200, 30, 30)]}
Dk = np.full((len(f), 7), 1e9)
for k, cs in ART.items():
    for c in cs:
        Dk[:, k] = np.minimum(Dk[:, k], np.linalg.norm(Lab - rgb2lab(np.array([[c]], float) / 255)[0, 0], axis=1))
l = Dk.argmin(1).astype(np.int16)
print(np.bincount(l, minlength=7))
np.savez(J + "color_r1/work/tex.npz", v=z["v"], f=f, l=l, frgb=rgb.astype(np.uint8), protect=np.zeros(len(f), bool))
