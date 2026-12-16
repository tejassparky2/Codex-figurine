"""mudra.py IN.npz OUT.npz : right hand -> index finger bent forward, its tip on the thumb tip (customer 2026-12-16, temple photo).
The old straight index finger is cut away (the middle finger gets a round side), a new finger is modelled as a smooth tapered tube with a nail, then joined.  Nothing else moves."""
import sys, numpy as np, manifold3d as m3, trimesh
from skimage.measure import marching_cubes
from scipy.spatial import cKDTree
inp, out = sys.argv[1:3]; z = np.load(inp); V, F, L, cap = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int), z["cap"].astype(bool)
H = 0.05
def tube(P, R, k=0.5):
    """signed distance (- inside) of a smooth chain of round cones"""
    P = np.array(P, float); R = np.array(R, float)
    def f(X):
        d = None
        for a, b, ra, rb in zip(P[:-1], P[1:], R[:-1], R[1:]):
            ab = b - a; t = np.clip(((X - a) @ ab) / (ab @ ab), 0, 1); e = np.linalg.norm(X - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
            if d is None: d = e
            else: h = np.clip(0.5 + 0.5 * (d - e) / k, 0, 1); d = d * (1 - h) + e * h - k * h * (1 - h)
        return d
    return f
def spline(P, R, n=40):
    from scipy.interpolate import CubicSpline
    P = np.array(P, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; u = np.linspace(0, t[-1], n); return CubicSpline(t, P)(u), np.interp(u, t, R)
def mesh(f, lo, hi):
    g = [np.arange(a, b + H, H) for a, b in zip(lo, hi)]; X = np.stack(np.meshgrid(*g, indexing="ij"), -1); D = f(X); v, t, _, _ = marching_cubes(D, 0.0, spacing=(H,) * 3); v += np.array([a[0] for a in g]); m = trimesh.Trimesh(v, t[:, ::-1]); m = m if m.volume > 0 else trimesh.Trimesh(v, t); return man(m.vertices, m.faces)
def man(v, f): x = m3.Manifold(m3.Mesh(np.asarray(v, np.float32), np.asarray(f, np.uint32))); assert x.status() == m3.Error.NoError, x.status(); return x
# --- finger measurements (mm, sections edge/sec.png): middle finger axis x -13.35, its side at x -12.15; index base crease z 82.6, axis (-10.9, -13.9); thumb tip axis (-8.35, -17), top z 85.0
MID = [(-13.3, -13.9, 80.5), (-13.3, -13.75, 84), (-13.3, -13.7, 87), (-13.3, -14.05, 89.3), (-13.3, -14.5, 90.4)]; MR = [1.45, 1.42, 1.40, 1.2, 0.85]
keep = tube(*spline(MID, MR), 0.3)
def cut(X):                                                                   # region to remove: right of the groove, above the crease, not the middle finger, not the chest, not the thumb
    x, y, w = X[..., 0], X[..., 1], X[..., 2]; box = np.maximum.reduce([-12.35 - x, x + 9.15, -15.75 - y, 82.75 - w - 0.25 * (x + 10.9), w - 92]); chest = y - (-12.45 + 0.42 * np.clip(w - 84.6, 0, 9)); return np.maximum.reduce([box, chest, -(keep(X)), -(thumb(X) - 0.15)])
TH = [(-8.3, -16.2, 80.2), (-8.35, -16.75, 82.5), (-8.35, -17.0, 83.9)]; thumb = tube(TH, [1.75, 1.7, 1.2], 0.3)
# round 2 (owner 2026-12-16 "make finger more smooth and size,position"): one even arch, as long and as thick as the old straight index (8.3 mm past the crease, 2.4 mm wide)
JT = np.array([(-11.0, -13.9, 80.6), (-10.95, -14.1, 83.0), (-10.6, -14.6, 86.25), (-9.0, -16.95, 86.15), (-8.5, -17.4, 84.55)])      # base, crease, middle joint, end joint, tip
def soft(P, R, it=4):                                                          # corner cutting: straight bones, rounded joints
    Q = np.c_[P, R]
    for _ in range(it): Q = np.r_[Q[:1], np.stack([0.72 * Q[:-1] + 0.28 * Q[1:], 0.28 * Q[:-1] + 0.72 * Q[1:]], 1).reshape(-1, Q.shape[1]), Q[-1:]]
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q[:, :3], axis=0), axis=1))]; u = np.linspace(0, t[-1], 80); return np.stack([np.interp(u, t, Q[:, k]) for k in range(4)], 1)
Q = soft(JT, [1.34, 1.25, 1.22, 1.13, 0.98]); SP, SR = Q[:, :3], Q[:, 3]; idx0 = tube(SP, SR, 0.06); _i = int(np.argmin(np.linalg.norm(SP - (0.62 * JT[3] + 0.38 * JT[4]), axis=1)))
def near(P): return int(np.argmin(np.linalg.norm(SP - P, axis=1)))
IN = JT[[1, 3]].mean(0) * 0.5 + JT[4] * 0.5 - np.array((0, 0, 1.0))                # a point inside the ring = the palm side of the finger
def crease(X):
    g = np.zeros(X.shape[:-1])
    for P, dep in ((JT[1], 0.10), (JT[2], 0.10), (JT[3], 0.08)):
        i = min(max(near(P), 2), 77); t = SP[i + 2] - SP[i - 2]; t /= np.linalg.norm(t); c = SP[i]; inn = (np.array((0.25, -1.0, 0)) if P is JT[1] or abs(P[2] - 83.0) < 1e-6 else IN - c); inn = inn - t * (inn @ t); inn /= np.linalg.norm(inn)
        q = X - c; h = q @ t; r = q - h[..., None] * t; n = np.linalg.norm(r, axis=-1); side = np.clip((r @ inn) / np.maximum(n, 1e-6) * 1.6 - 0.2, 0, 1); g += dep * np.exp(-(h / 0.15) ** 2) * side * (n < 2.0)
    return g
NT = SP[_i + 1] - SP[_i - 1]; NT /= np.linalg.norm(NT)                  # nail: on the outside of the last bone
NO = -(SP[_i + 6] + SP[_i - 6] - 2 * SP[_i]); NO -= NT * (NO @ NT); NO += np.array((0, -0.35, 0)) * np.linalg.norm(NO); NO -= NT * (NO @ NT); NO /= np.linalg.norm(NO); NC = SP[_i] + NO * SR[_i]; print("nail at", NC.round(2), "faces", NO.round(2))
def nail(X):
    s = np.cross(NT, NO); q = X - NC; a, b, h = q @ s, q @ NT, q @ NO; return np.maximum((np.abs(a / 0.62) ** 2.6 + np.abs(b / 0.78) ** 2.6) ** (1 / 2.6) * 0.62 - 0.62, np.abs(h) - 0.7)
def finger(X): d = idx0(X); e = nail(X); g = np.clip(-e / 0.16, 0, 1); return d + 0.07 * g * g * (3 - 2 * g) + crease(X)      # shallow nail, soft rim
A = man(V, F); B = A - mesh(cut, (-13.2, -16.2, 81.5), (-7.5, -8, 92.6)); C = B + mesh(finger, (-12.6, -20.2, 79), (-6.8, -12, 89.2))
print("volume", round(A.volume(), 2), round(B.volume(), 2), round(C.volume(), 2), "parts", len(C.decompose()))
parts = sorted(C.decompose(), key=lambda p: -p.volume()); C = parts[0]; print("dropped", [round(p.volume(), 3) for p in parts[1:]])
m = C.to_mesh(); v, f = np.asarray(m.vert_properties, float)[:, :3], np.asarray(m.tri_verts, np.int64)
d, i = cKDTree(V).query(v, distance_upper_bound=2e-5); v = np.where(np.isfinite(d)[:, None], V[np.minimum(i, len(V) - 1)], v); new = ~np.isfinite(d)
# soften the joint rings (only new vertices and their close neighbours in the hand)
e = np.unique(np.sort(np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1), axis=0); from scipy.sparse import coo_matrix
cen0 = V[F].mean(1); tr = cKDTree(cen0); fc = v[f].mean(1); dd, ii = tr.query(fc); isnew = new[f].any(1); seamv = np.unique(f[isnew]); old = np.setdiff1d(seamv, np.flatnonzero(new))
fe = idx0(v); cu = cut(v); ring = (np.abs(fe) < 0.5) & new; nb = cKDTree(v[np.flatnonzero(~new)]) if (~new).any() else None
mixed = np.zeros(len(v), bool); dA = np.abs(tube(SP, SR, .25)(v)); onhand = cKDTree(V).query(v)[0]
bd = np.unique(e[(new[e[:, 0]] != new[e[:, 1]])].ravel()); dist = cKDTree(v[bd]).query(v)[0] if len(bd) else np.full(len(v), 9.); w = np.clip(1 - dist / np.where(v[:, 2] < 84.2, np.where(v[:, 0] < -9.9, 1.0, 0.5), 0.55), 0, 1) * ((v[:, 2] > 79.5) & (v[:, 2] < 92) & (v[:, 0] < -6.5) & (v[:, 0] > -13.5) & (v[:, 1] < -11.5))
W = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(v),) * 2).tocsr(); dg = np.asarray(W.sum(1)).ravel()
for it in range(60): lap = (W @ v) / dg[:, None] - v; v = v + (0.5 if it % 2 == 0 else -0.42) * w[:, None] * lap
l = L[ii]; cp = cap[ii] & (dd < 1e-3); l[(fc[:, 0] < -6.5) & (fc[:, 0] > -13.6) & (fc[:, 2] > 79) & (fc[:, 2] < 92.5) & (fc[:, 1] < -12.6) & isnew] = 0
np.savez(out, v=v, f=f, l=l, cap=cp); t = trimesh.Trimesh(v, f, process=False); print(out, len(F), "->", len(f), "watertight", t.is_watertight, "bodies", t.body_count)
