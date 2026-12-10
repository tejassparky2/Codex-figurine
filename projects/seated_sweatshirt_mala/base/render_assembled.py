"""Bust seated in its base + plaque, flat-lit front and 3/4 (owner 2026-12-11 "Show me with model in base")."""
import sys, numpy as np
from PIL import Image
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\projects\family_70th_birthday\color\glasses_fuse")
import raycam
import os
a = np.load(os.environ.get("ASM", "base/assembled.npz")); z = np.load(os.environ.get("FIG", "color_r1g/final_r1i_fuse.npz"))
FIG = {0: (183,154,119), 1: (20,20,22), 2: (250,250,250), 3: (187,29,17)}
V = [z["v"] + a["fig_off"], a["bv"], a["pv"]]; F = [z["f"], a["bf"], a["pf"]]
C = [np.array([FIG[int(l)] for l in range(4)])[np.clip(z["l"], 0, 3)],
     np.tile([[38, 38, 42]], (len(a["bf"]), 1)),
     np.where((a["pl"] > 0)[:, None], [[250, 250, 250]], [[38, 38, 42]])]
off = 0; FF = []
for v, f in zip(V, F): FF.append(f + off); off += len(v)
VV = np.vstack(V); FF = np.vstack(FF); CC = np.vstack(C).astype(float)
sc = raycam.scene_of(VV, FF)
lo, hi = VV.min(0), VV.max(0); ctr = (lo + hi) / 2; R = np.linalg.norm(hi - lo) / 2
def shot(yaw, elev=8, px=1100):
    t, e = np.radians(yaw), np.radians(elev)
    d = np.array([np.sin(t) * np.cos(e), np.cos(t) * np.cos(e), -np.sin(e)])   # looking toward +y (front = -y side)
    up = np.array([0, 0, 1.0]); r = np.cross(d, up); r /= np.linalg.norm(r); u = np.cross(r, d)
    s = np.linspace(-R * 1.05, R * 1.05, px); X, Y = np.meshgrid(s, -s)
    org = (ctr - 3 * R * d + X[..., None] * r + Y[..., None] * u).reshape(-1, 3).astype(np.float32)
    res = sc.run(org, np.repeat(d[None].astype(np.float32), len(org), 0), output=1)
    hit = res["geomID"] >= 0; pid = res["primID"][hit]
    f = FF[pid]; n = np.cross(VV[f[:,1]]-VV[f[:,0]], VV[f[:,2]]-VV[f[:,0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    L = np.array([-0.4, -0.8, 0.6]); L /= np.linalg.norm(L)
    sh = 0.55 + 0.30 * np.abs(n @ d) + 0.2 * np.clip(n @ L, 0, 1)
    img = np.full((len(org), 3), 246.0); img[hit] = np.clip(CC[pid] * sh[:, None], 0, 255)
    return Image.fromarray(img.reshape(px, px, 3).astype(np.uint8))
import sys as _s
if len(_s.argv) > 1:
    shot(float(_s.argv[1]), float(_s.argv[2]), 1300).save(_s.argv[3]); print("ok one"); raise SystemExit
W = Image.new("RGB", (2200, 1100), "white")
W.paste(shot(0), (0, 0)); W.paste(shot(-35), (1100, 0))
W.save("renders/bust_on_base.png"); print("ok", lo.round(1), hi.round(1))
