"""Best straight insertion direction for each touching pair (and for one part against several), searched over a
sphere of directions.  Overlap = how far B would pass through A on its way in (mm) and over what area.
usage: python assembly_search.py parts_dir"""
import sys, itertools
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
H = Path(__file__).resolve().parents[1]
D = H / (sys.argv[1] if len(sys.argv) > 1 else "parts")
NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
TOL = 0.25
P = {}
for n in NAMES:
    z = np.load(D / f"{n}.npz"); V, F = z["v"].astype(float), z["f"].astype(np.int64)
    P[n] = np.r_[V, V[F].mean(1)]
def frame(d):
    d = np.asarray(d, float); d /= np.linalg.norm(d)
    a = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(d, a); u /= np.linalg.norm(u); v = np.cross(d, u)
    return d, u, v
def overlap(As, B, d, cell, step):
    d, u, v = frame(d)
    A = np.concatenate([a[::step] for a in As]); Bs = B[::step]
    lo = np.minimum(np.c_[A @ u, A @ v].min(0), np.c_[Bs @ u, Bs @ v].min(0)) - 1
    ka = np.floor((np.c_[A @ u, A @ v] - lo) / cell).astype(np.int64); ka = ka[:, 0] * 1000000 + ka[:, 1]
    kb = np.floor((np.c_[Bs @ u, Bs @ v] - lo) / cell).astype(np.int64); kb = kb[:, 0] * 1000000 + kb[:, 1]
    ua, ia = np.unique(ka, return_inverse=True); amin = np.full(len(ua), np.inf); np.minimum.at(amin, ia, A @ d)
    ub, ib = np.unique(kb, return_inverse=True); bmax = np.full(len(ub), -np.inf); np.maximum.at(bmax, ib, Bs @ d)
    com, xa, xb = np.intersect1d(ua, ub, return_indices=True)
    if not len(com):
        return 0.0, 0.0, None
    pen = bmax[xb] - amin[xa]; bad = pen > TOL
    if not bad.any():
        return float(max(pen.max(), 0)), 0.0, None
    j = np.flatnonzero(bad)[pen[bad].argmax()]; sel = kb == com[j]
    return float(pen.max()), float(bad.sum() * cell * cell), Bs[sel].mean(0)
def sphere(n):
    i = np.arange(n) + 0.5; phi = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** 0.5) * i
    return np.c_[np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)]
DIRS = sphere(300)
def best(As, B, label):
    res = []
    for d in DIRS:
        pen, ar, w = overlap(As, B, d, 0.4, 4)
        res.append((ar, pen, tuple(np.round(d, 2))))
    res.sort()
    top = []
    for ar, pen, d in res[:6]:
        pen2, ar2, w = overlap(As, B, np.array(d), 0.2, 1)
        top.append((ar2, pen2, d, w))
    top.sort()
    ar, pen, d, w = top[0]
    desc = f"dir ({d[0]:+.2f},{d[1]:+.2f},{d[2]:+.2f})"
    wtxt = "" if w is None else f" at x {w[0]:.1f} y {w[1]:.1f} z {w[2]:.1f}"
    print(f"  {label:34s} best {desc}: overlap {pen:5.2f} mm over {ar:6.1f} mm2{wtxt}", flush=True)
    return top[0]
import sys as _s
ONLY = _s.argv[2] if len(_s.argv) > 2 else "all"
if ONLY in ("all", "steps"):
    best([P["dad"]], P["girl"], "girl into dad")
    best([P["grandma"]], np.r_[P["dad"], P["girl"]], "dad+girl (glued) into grandma")
    best([P["mom"]], P["boy"], "boy into mom")
if ONLY == "all":
    for a, b in [("grandma", "dad"), ("grandma", "girl"), ("dad", "girl"), ("mom", "boy")]:
        best([P[a]], P[b], f"{b} into {a}")
