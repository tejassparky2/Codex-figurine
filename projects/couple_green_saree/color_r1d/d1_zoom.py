"""zoom in the face frame: d1_zoom.py part.npz mask.npy out.png a b half [views]  (mask faces blue; '-' = none)"""
import sys
import numpy as np
sys.path.insert(0, __import__("os").path.dirname(__file__))
import r1d, rv, ffcam
who = "groom" if "bride" not in sys.argv[1] else "bride"
z = r1d.load(sys.argv[1], who)
L = z["l"].astype(np.int16).copy()
if sys.argv[2] != "-":
    m = np.load(sys.argv[2]); L[m] = 7
a, b, half = float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])
views = [tuple(int(t) for t in v.split(":")) for v in sys.argv[7].split(",")] if len(sys.argv) > 7 else [(0, 0), (35, 0), (-35, 0), (0, 35)]
lk = rv.Look(z["V"], z["f"], L)
tiles = r1d.face_shots(lk, who, views, half=half, W=500, ab=(a, b), modes=("grey", "flat"))
rv.grid(tiles, 4).save(sys.argv[3]); print("wrote", sys.argv[3])
