"""Turn the bust about Z so the torso (flat-bottom long axis) is square to the base front (owner 2026-12-11:
"Only face turns body be straight like art").  usage: rotate_bust.py in.npz out.npz DEG"""
import sys, numpy as np
src, dst, deg = sys.argv[1], sys.argv[2], float(sys.argv[3])
z = dict(np.load(src)); V = z["v"].astype(float); F = z["f"]
c = V[F].mean(1); b = c[:, 2] < 0.3; o = c[b].mean(0); o[2] = 0
t = np.radians(deg); R = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]])
z["v"] = (V - o) @ R.T + o
np.savez(dst, **z); print("turned", deg, "deg about", o.round(2), "->", dst)
