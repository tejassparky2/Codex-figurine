"""color_v8 s4b: groom eye WINGS -> skin.  Keeps the approved r1e lash band and iris exactly (black never changes):
per eye a trimmed sphere fit on the white round the iris (head frame +-0.8 u, +-0.35 v), refit on the on-sphere white,
then a conforming cut along the iso-surface |p - c| - r = T (only vertices of all-white faces carry the field, so no
black or skin face is split) and white faces with |p-c|-r > T -> skin (the outer-corner wings seen at yaw 45-90).
usage: s4b_gwings.py in.npz out.npz [T_L] [T_R] [--probe]"""
import sys, json
from pathlib import Path
H0 = Path(__file__).resolve().parent; sys.path.insert(0, str(H0))
import numpy as np, v8
from face_trace import cut_split
z = dict(np.load(sys.argv[1])); OUT = sys.argv[2]
TT = {"eye_l_3d": float(sys.argv[3]) if len(sys.argv) > 3 else 0.2, "eye_r_3d": float(sys.argv[4]) if len(sys.argv) > 4 else 0.2}
PROBE = "--probe" in sys.argv
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
akeys = [k for k in ("parent", "s4frame") if k in z]
fr = json.load(open(H0 / "work/frames.json")); o, R, U, N, D = v8.frame("groom"); rep = {}


def fit_sphere(P):
    A = np.c_[2 * P, np.ones(len(P))]; b = (P * P).sum(1)
    x, *_ = np.linalg.lstsq(A, b, rcond=None); c = x[:3]; return c, float(np.sqrt(max(x[3] + c @ c, 1e-9)))


for k in ("eye_l_3d", "eye_r_3d"):
    e = np.asarray(fr["groom"][k], float)
    c = V[F].mean(1); ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    GL = z["s4frame"].astype(bool) if "s4frame" in z else np.zeros(len(F), bool)
    zone = (per == 0) & (np.linalg.norm(c - e, axis=1) < 2.9) & ~GL
    W = zone & (L == v8.WHITE)
    q = c - e; a_, b_ = q @ R, q @ U
    seed = W & (np.abs(a_) < 2.0) & (np.abs(b_) < 0.5)   # the white beside the iris = the ball
    P = c[seed]
    for it in range(4):
        ctr, rad = fit_sphere(P); d = np.abs(np.linalg.norm(P - ctr, axis=1) - rad)
        P = P[d < max(np.percentile(d, 80), 0.02)]
    for it in range(2):
        dd = np.linalg.norm(c - ctr, axis=1) - rad
        on = W & (np.abs(dd) < 0.06) & (np.linalg.norm(c - e, axis=1) < 2.0)
        ctr, rad = fit_sphere(c[on])
    dd = np.linalg.norm(c - ctr, axis=1) - rad
    resid = float(np.sqrt(np.mean(dd[on] ** 2)))
    T = TT[k]
    off = {t: round(float(ar[W & (dd > t)].sum()), 4) for t in (0.1, 0.2, 0.3, 0.4, 0.6)}
    r_ = dict(r=round(rad, 3), resid=round(resid, 4), white_mm2=round(float(ar[W].sum()), 3), off_mm2=off, T=T)
    if PROBE:
        rep[k] = r_; print(k, r_); continue
    # field on vertices of ALL-white zone faces only
    s = np.full(len(V), np.nan)
    vs = np.unique(F[W]); s[vs] = T - (np.linalg.norm(V[vs] - ctr, axis=1) - rad)
    s[np.unique(F[~W])] = np.nan
    # smooth the field over the white faces' vertex graph (SMOOTH iterations of neighbour mean): a straighter iso-line
    import os
    for it in range(int(os.environ.get("GW_SMOOTH", "0"))):
        E = np.concatenate([F[W][:, [0, 1]], F[W][:, [1, 2]], F[W][:, [2, 0]]]); E = np.concatenate([E, E[:, ::-1]])
        okE = np.isfinite(s[E[:, 0]]) & np.isfinite(s[E[:, 1]]); E = E[okE]
        acc = np.bincount(E[:, 0], weights=s[E[:, 1]], minlength=len(V)); cnt = np.bincount(E[:, 0], minlength=len(V))
        fin = np.isfinite(s) & (cnt > 0); s2 = s.copy(); s2[fin] = 0.5 * s[fin] + 0.5 * acc[fin] / cnt[fin]; s = s2
    extra = [L, per, prot] + [z[kk].astype(np.int64) for kk in akeys]
    V, F, outa, ncut = cut_split(V, F, s, extra)
    L, per, prot = outa[0], outa[1].astype(np.int64), outa[2].astype(bool)
    for kk, arr in zip(akeys, outa[3:]):
        z[kk] = arr
    s = np.concatenate([s, np.zeros(len(V) - len(s))]); sfc = np.where(np.isfinite(s[F]).all(1), s[F].mean(1), 1.0)
    c = V[F].mean(1); ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    GL = z["s4frame"].astype(bool) if "s4frame" in z else np.zeros(len(F), bool)
    zone = (per == 0) & (np.linalg.norm(c - e, axis=1) < 2.9) & ~GL
    dd = np.linalg.norm(c - ctr, axis=1) - rad
    m = zone & (L == v8.WHITE) & (dd > T) if not int(__import__("os").environ.get("GW_SMOOTH", "0")) else zone & (L == v8.WHITE) & (sfc < 0)
    L[m] = v8.SKIN
    r_.update(cut=int(ncut), to_skin_mm2=round(float(ar[m].sum()), 4)); rep[k] = r_; print(k, r_, flush=True)
if not PROBE:
    z.update(v=V.astype(z["v"].dtype), f=F.astype(z["f"].dtype), l=L.astype(z["l"].dtype), person=per.astype(z["person"].dtype),
             protect=prot.astype(z["protect"].dtype))
    np.savez(OUT, **z)
json.dump(rep, open(H0 / "work/s4b_gwings.json", "w"), indent=1)
