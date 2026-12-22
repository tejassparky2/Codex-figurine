"""probe: surface h and slope dh/da along the brow rows (face frame) -> where the temple wrap starts"""
import sys, os, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "color_r1e"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "color_r1", "face"))
import r1e, hmap
z = r1e.load(sys.argv[1], "bride"); V = z["V"]; F = z["f"]; cap = z["cap"].astype(bool)
o, eu, ev, en, _ = r1e.frame("bride")
PPM = 40
g = hmap.grid(V, F, ~cap, o, eu, ev, en, ab=(0, 0.9), half=7.6, ppm=PPM)
W = g["W"]; jj, ii = np.meshgrid(np.arange(W), np.arange(W)); ok = g["fid"] >= 0
Aa = np.c_[jj[ok], ii[ok], np.ones(ok.sum())]
ca = np.linalg.lstsq(Aa, g["a"][ok], rcond=None)[0]; cb = np.linalg.lstsq(Aa, g["b"][ok], rcond=None)[0]
A2 = ca[0] * jj + ca[1] * ii + ca[2]; B2 = cb[0] * jj + cb[1] * ii + cb[2]
h = g["h"]
for bb in (1.4, 1.8, 2.2):
    i = int(np.argmin(np.abs(B2[:, W // 2] - bb)))
    row = h[i]; ar = A2[i]
    print(f"b={bb}")
    for a0 in (-7.0, -6.5, -6.0, -5.5, -5.0, -4.5, -4.0, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0):
        j = int(np.argmin(np.abs(ar - a0))); j1 = min(j + 4, W - 1); j0 = max(j - 4, 0)
        sl = (row[j1] - row[j0]) / (ar[j1] - ar[j0])
        print(f"  a {a0:+.1f} h {row[j]:+.2f} dh/da {sl:+.2f} angle {np.degrees(np.arctan(abs(sl))):.0f}")
