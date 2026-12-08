"""r1d G4: bride bangles by the SCULPTED rings (BRIEF item 5).
Per wrist (ball round the r1c stack centre, PART frame):
 1 grooves = the most concave faces of the stack (umbrella-smoothed concavity, family r14 snap measure);
 2 wrist AXIS = the direction in which the groove faces' heights t = C.a are most PEAKED (each groove is a circle in
   a plane across the axis -> one sharp peak per groove); brute force over the hemisphere then refined; the axis point
   = circle fit of the groove points across the axis.  (A surface-of-revolution normal fit did not converge here:
   the rings are nearly spherical caps; c13's eigen-axis was off by ~30 deg.)
 3 groove planes = the peaks of the t histogram; ring k = the faces between groove k-1 and k (whole ring: outer,
   inner, hidden faces) inside the stack radius band; colour per ring by the ART order (gold / green bands, gold at
   both ends), each boundary is a PLANE CUT exactly at the groove (sub-triangle, smooth by construction);
 4 skin faces inside the stack band between rings -> the ring colour (no skin gap in the sculpt there).
usage: g4_bangles.py in.npz in_prot.npy out.npz [--dry]   (writes out_prot.npy, out.npz.json, work/g4_*.png)"""
import sys, os, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1d  # noqa
from face_trace import cut_split  # noqa

WRISTS = {"right": [15.0, -31.0, 114.0], "left": [-1.0, -25.5, 112.5]}
R_BALL = float(os.environ.get("R_BALL", 7.0))
GOLD, GREEN, SKIN = 3, 4, 0
dry = "--dry" in sys.argv
z = dict(np.load(sys.argv[1]))
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
cap = z["cap"].astype(bool); src = z["src"].astype(np.int64)
prot = np.load(sys.argv[2]).astype(bool)


def geom(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = 0.5 * np.linalg.norm(n, axis=1)
    return V[F].mean(1), n / np.maximum(2 * A, 1e-12)[:, None], A


def fib(n):
    i = np.arange(n) + 0.5; phi = np.arccos(1 - i / n); th = np.pi * (1 + 5 ** 0.5) * i   # hemisphere (z>=0)
    return np.c_[np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)]


def peaky(t, w, bw=0.06):
    lo, hi = t.min(), t.max()
    h, _ = np.histogram(t, bins=max(int((hi - lo) / bw), 4), weights=w)
    h = gaussian_filter1d(h.astype(float), 0.7); h /= max(h.sum(), 1e-12)
    return float((h ** 2).sum())


rep = {}
C, N, A = geom(V, F)
plan = []
for name, ctr in WRISTS.items():
    ctr = np.asarray(ctr, float)
    near = np.flatnonzero(np.linalg.norm(C - ctr, axis=1) < R_BALL)
    sub = F[near]; vid, inv = np.unique(sub, return_inverse=True); Fl = inv.reshape(-1, 3); P = V[vid]
    ii = np.r_[Fl[:, 0], Fl[:, 1], Fl[:, 2]]; jj = np.r_[Fl[:, 1], Fl[:, 2], Fl[:, 0]]
    Wm = coo_matrix((np.ones(len(ii)), (ii, jj)), shape=(len(P), len(P))).tocsr(); Wm = Wm + Wm.T; Wm.data[:] = 1
    deg = np.maximum(np.asarray(Wm.sum(1)).ravel(), 1)
    vn = np.zeros_like(P)
    for k in range(3):
        np.add.at(vn, Fl[:, k], N[near] * A[near, None])
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    S = P.copy()
    for _ in range(8):
        S = 0.5 * S + 0.5 * (Wm @ S) / deg[:, None]
    Hc = ((S - P) * vn).sum(1)                       # > 0 concave
    hf = Hc[Fl].mean(1)
    onb = np.isin(L[near], [GOLD, GREEN])
    thr = np.percentile(hf[onb], 85)
    grv = onb & (hf > thr)
    G = C[near][grv]; wG = A[near][grv] * hf[grv]
    # axis search
    D = fib(6000)
    sc = np.array([peaky(G @ d, wG) for d in D])
    best = D[np.argmax(sc)]
    for step in (0.06, 0.02, 0.007):
        e1 = np.cross(best, [1, 0, 0] if abs(best[0]) < 0.9 else [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(best, e1)
        cand = [best + step * (i * e1 + j * e2) for i in range(-4, 5) for j in range(-4, 5)]
        cand = [c_ / np.linalg.norm(c_) for c_ in cand]
        s_ = [peaky(G @ c_, wG, 0.04) for c_ in cand]
        best = cand[int(np.argmax(s_))]
    a = best
    # groove peaks
    tG = G @ a
    bw = 0.03
    h, edges = np.histogram(tG, bins=np.arange(tG.min() - 0.3, tG.max() + 0.3, bw), weights=wG)
    hs = gaussian_filter1d(h.astype(float), 1.5); mids = 0.5 * (edges[1:] + edges[:-1])
    pk, pr = find_peaks(hs, prominence=hs.max() * float(os.environ.get("PROM", 0.06)), distance=int(0.35 / bw))
    grooves = mids[pk]
    # axis point: circle fit of the groove points across the axis
    e1 = np.cross(a, [1, 0, 0] if abs(a[0]) < 0.9 else [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(a, e1)
    near_pk = np.min(np.abs(tG[:, None] - grooves[None, :]), 1) < 0.12
    u = np.c_[G[near_pk] @ e1, G[near_pk] @ e2]
    M_ = np.c_[2 * u, np.ones(len(u))]; sol = np.linalg.lstsq(M_, (u ** 2).sum(1), rcond=None)[0]
    cu = sol[:2]; rg = np.sqrt(sol[2] + cu @ cu)
    c0 = cu[0] * e1 + cu[1] * e2
    Wv = C[near]; t = Wv @ a; rr = np.linalg.norm(np.c_[Wv @ e1, Wv @ e2] - cu, axis=1)
    # groove depth test: a real groove is a radial MINIMUM (seams on the ring tops are concave but high)
    radial = np.einsum("ij,ij->i", N[near], np.c_[np.zeros(len(near))] + 0) if False else None
    Wd_ = C[near]; uu = np.c_[Wd_ @ e1, Wd_ @ e2] - cu; rr_ = np.linalg.norm(uu, axis=1)
    rad_ = ((N[near] @ e1) * uu[:, 0] + (N[near] @ e2) * uu[:, 1]) / np.maximum(rr_, 1e-9)
    outw = onb & (rad_ > 0.5) & (rr_ > rg - 1.0) & (rr_ < rg + 2.0)
    depth = []
    for g_ in grooves:
        # per theta sector: r at the groove vs the max r within +-0.45 mm (the crests), median over sectors
        th_ = np.arctan2(uu[:, 1], uu[:, 0]); ds = []
        for s0 in np.linspace(-np.pi, np.pi, 13)[:-1]:
            sec = outw & (th_ >= s0) & (th_ < s0 + np.pi / 6)
            at = sec & (np.abs(t - g_) < 0.05); side = sec & (np.abs(t - g_) < 0.45)
            if at.sum() >= 3 and side.sum() >= 10:
                ds.append(np.percentile(rr_[side], 90) - np.median(rr_[at]))
        depth.append(float(np.median(ds)) if ds else np.nan)
    depth = np.array(depth)
    keep_g = depth > float(os.environ.get("DEPTH_MIN", 0.12))
    rep_all = {"cand_t": grooves.round(3).tolist(), "cand_depth": np.round(depth, 3).tolist()}
    grooves = grooves[keep_g]
    rep[name] = {**rep_all, "axis": a.round(4).tolist(), "axis_point_perp": c0.round(3).tolist(), "groove_r": round(float(rg), 2),
                 "grooves_t": grooves.round(3).tolist(), "peak_prom": (pr["prominences"] / hs.max()).round(2).tolist(),
                 "ring_widths": np.diff(grooves).round(2).tolist(), "score": round(float(sc.max()), 4)}
    print(name, json.dumps(rep[name]))
    # profile plot: t histogram + r of outward gold/green faces
    Wd, Hd = 900, 320
    im = Image.new("RGB", (Wd, Hd), "white"); d = ImageDraw.Draw(im)
    tlo, thi = mids[0], mids[-1]
    X = lambda tt: int((tt - tlo) / (thi - tlo) * (Wd - 20) + 10)
    d.line([(X(m_), int(150 - 140 * v_ / hs.max())) for m_, v_ in zip(mids, hs)], fill=(0, 0, 0), width=2)
    for g_ in grooves:
        d.line([(X(g_), 0), (X(g_), Hd)], fill=(200, 0, 0))
    m = onb
    for k in np.flatnonzero(m)[::7]:
        col = (230, 180, 0) if L[near][k] == GOLD else (0, 150, 30)
        y = int(Hd - 10 - (rr[k] - (rg - 2)) / 4 * 150)
        if 160 < y < Hd:
            d.point((X(t[k]), y), fill=col)
    im.save(f"work/g4_prof_{name}.png")
    plan.append((name, ctr, a, e1, e2, cu, rg, grooves))
json.dump(rep, open(sys.argv[3] + ".json", "w"), indent=1)
if os.environ.get("DBG"):
    Ld = L.copy()
    for (name, ctr, a, e1, e2, cu, rg, grooves) in plan:
        near = np.flatnonzero(np.linalg.norm(C - ctr, axis=1) < R_BALL)
        Wv = C[near]; t = Wv @ a; rr = np.linalg.norm(np.c_[Wv @ e1, Wv @ e2] - cu, axis=1)
        band = (rr > rg - 1.2) & (rr < rg + 1.8) & np.isin(L[near], [GOLD, GREEN, SKIN]) & (t > grooves[0] - 1.5) & (t < grooves[-1] + 1.5)
        k = np.searchsorted(grooves, t)
        Ld[near[band]] = 6
        dg = np.abs(t[:, None] - grooves[None, :]); kk = dg.argmin(1); dm = dg.min(1)
        Ld[near[band & (dm < 0.05)]] = np.where(kk[band & (dm < 0.05)] % 2 == 0, 7, 8)
    out = dict(z); out["l"] = Ld.astype(np.int16); np.savez(os.environ["DBG"], **out)
if dry:
    sys.exit(0)
