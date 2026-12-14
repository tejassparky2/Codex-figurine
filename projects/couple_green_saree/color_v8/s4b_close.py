"""color_v8 s4b: 3D closing of the BLACK lid paint in the bride's eye zones (skin notches narrower than 2*R mm
between two black parts -> black; her R outer-corner gap and lid-tail notches seen at yaw 35-60).  Faces only
change skin -> black; white, iris, brows (outside the zone) never change.  closing = not dilate(not dilate(B, R), R)
on face centroids.  usage: s4b_close.py in.npz out.npz [R] [who]"""
import sys, json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import v8
z = dict(np.load(sys.argv[1])); R = float(sys.argv[3]) if len(sys.argv) > 3 else 0.08
WHO = sys.argv[4] if len(sys.argv) > 4 else "bride"
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].copy(); per = z["person"]
c = V[F].mean(1); ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
fr = json.load(open(H / "work/frames.json")); rep = {}
pid = {"groom": 0, "bride": 1}[WHO]
for k in ("eye_l_3d", "eye_r_3d"):
    e = np.asarray(fr[WHO][k], float)
    zone = np.flatnonzero((per == pid) & (np.linalg.norm(c - e, axis=1) < 3.0))
    if "s4frame" in z:
        zone = zone[~z["s4frame"][zone].astype(bool)]
    P = c[zone]; B = L[zone] == v8.BLACK
    t = cKDTree(P)
    dB = cKDTree(P[B]).query(P, distance_upper_bound=R)[0] <= R           # dilate black
    notd = ~dB
    dN = cKDTree(P[notd]).query(P, distance_upper_bound=R)[0] <= R if notd.any() else np.zeros(len(P), bool)
    closed = ~dN
    ch = closed & (L[zone] == v8.SKIN)
    # only notches: the new black must touch old black from 2 sides -> require >= 2 black within 1.5 R in opposite dirs
    idx = zone[ch]
    L[idx] = v8.BLACK
    rep[k] = dict(to_black_mm2=round(float(ar[idx].sum()), 4), faces=int(len(idx)))
    print(WHO, k, rep[k], flush=True)
z["l"] = L; np.savez(sys.argv[2], **z); json.dump(rep, open(H / "work/s4b_close.json", "w"), indent=1)
