"""A20 shipping strength (owner 2026-12-11: "If any part week make it strong enough to survive shipping").
Thicken every weak point the fragile gate found (section < TARGET mm2) by moving surface vertices outward along their
normals with a smooth falloff; paint (face labels) unchanged, face count unchanged.
  figure: weak points from work/weak_Figure_<id>.npy (npz frame: x y z section).  Fist lips next to the wand tunnel are
          thickened ONE-SIDED: vertices within TUNNEL_KEEP of the wand axis never move (the wand fit stays 2.2 mm).
  wand:   gold horn walls thinner than WALL_MIN (ray thickness) are grown to WALL_MIN.
usage: a20_strengthen.py figure IN.npz OUT.npz | wand IN.npz OUT.npz"""
import sys, glob, numpy as np
from scipy.spatial import cKDTree

TARGET = 2.7          # mm2: glasses rims that survived (PROVEN_METHODS S1)
SIGMA = float(__import__("os").environ.get("A20_SIGMA", 1.1))  # mm falloff
TUNNEL_KEEP = 2.9     # mm from the wand axis: never moved
WALL_MIN = 1.0        # mm, wand horns
C0 = np.array([-12.70355488, -20.50539084, 90.17552636]); AX = np.array([-0.09700185, -0.13020093, 0.98673115]); AX /= np.linalg.norm(AX)


def vnormals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, F[:, k], n)
    return N / (np.linalg.norm(N, axis=1)[:, None] + 1e-30)


def radial(P):
    d = P - C0; t = d @ AX
    return np.linalg.norm(d - np.outer(t, AX), axis=1)


def figure(src, dst, prefix="Figure"):
    z = dict(np.load(src)); V = z["v"].astype(float); F = z["f"]; L = z["l"]
    N = vnormals(V, F); disp = np.zeros(len(V)); tree = cKDTree(V)
    vlab = np.full(len(V), -1); vlab[F[:, 0]] = L; vlab[F[:, 1]] = L; vlab[F[:, 2]] = L
    keep = radial(V) < TUNNEL_KEEP
    for fn in sorted(glob.glob(f"work/weak_{prefix}_*.npy")):
        W = np.load(fn)
        for x, y, zz, sec in W:
            if sec >= TARGET:
                continue
            d0 = 2 * np.sqrt(sec / np.pi); d1 = 2 * np.sqrt(TARGET / np.pi)
            p = np.array([x, y, zz]); near_tunnel = radial(p[None])[0] < TUNNEL_KEEP + 1.0
            delta = (d1 - d0) * (1.0 if near_tunnel else 0.5)      # one-sided at the tunnel, both sides elsewhere
            idx = np.array(tree.query_ball_point(p, 3 * SIGMA))
            if not len(idx):
                continue
            w = np.exp(-(np.linalg.norm(V[idx] - p, axis=1) / SIGMA) ** 2)
            disp[idx] = np.maximum(disp[idx], delta * w)
            print(f"{fn[-10:]} sec {sec:.2f} -> delta {delta:.2f} mm {'one-sided' if near_tunnel else 'both sides'}, {len(idx)} verts")
    disp[keep] = 0.0
    V2 = V + N * disp[:, None]
    print(f"moved {np.count_nonzero(disp > 1e-4)} vertices, max {disp.max():.3f} mm")
    z["v"] = V2.astype(z["v"].dtype); np.savez(dst, **z)


def wand(src, dst):
    import trimesh
    z = dict(np.load(src)); V = z["v"].astype(float); F = z["f"]; L = z["l"]
    m = trimesh.Trimesh(V, F, process=False); N = vnormals(V, F)
    gold_v = np.unique(F[L == 0])
    tt = (V[gold_v] - C0) @ AX
    cand = gold_v[(tt > 45) & (radial(V[gold_v]) > 2.6)]            # moon region, not the rod
    o = V[cand] - N[cand] * 1e-3
    loc, ri, ti = m.ray.intersects_location(o, -N[cand], multiple_hits=False)
    th = np.full(len(cand), np.inf); th[ri] = np.linalg.norm(loc - o[ri], axis=1)
    thin = th < WALL_MIN
    print(f"moon vertices {len(cand)}, thinner than {WALL_MIN} mm: {thin.sum()} (min {th.min():.2f})")
    disp = np.zeros(len(V)); disp[cand[thin]] = (WALL_MIN - th[thin]) / 2
    # smooth the growth so the horn stays a clean taper
    tree = cKDTree(V[cand]); nb = tree.query_ball_point(V[cand], 0.8)
    sm = np.array([disp[cand][n].max() * 0.5 + disp[cand][n].mean() * 0.5 for n in nb]); disp[cand] = np.maximum(disp[cand], sm)
    V2 = V + N * disp[:, None]
    print(f"moved {np.count_nonzero(disp > 1e-4)} vertices, max {disp.max():.3f} mm")
    z["v"] = V2; np.savez(dst, **z)


if __name__ == "__main__":
    if sys.argv[1] == "wandpts":
        figure(sys.argv[2], sys.argv[3], "Wand")
    else:
        {"figure": figure, "wand": wand}[sys.argv[1]](sys.argv[2], sys.argv[3])


def smooth_disp(orig_npz, grown_npz, out_npz, iters=40):
    """Smooth the growth so it reads as clay, not bumps: Laplacian-smooth the displacement field over the surface,
    tunnel walls pinned at 0 with a soft fade 2.3..3.2 mm from the wand axis; keep the larger of smoothed/raw*0.85
    magnitude so the strength gain survives."""
    import scipy.sparse as sp
    a = dict(np.load(orig_npz)); b = np.load(grown_npz)
    V = a["v"].astype(float); F = a["f"]; D = b["v"].astype(float) - V
    n = len(V)
    I = np.r_[F[:, 0], F[:, 1], F[:, 2], F[:, 1], F[:, 2], F[:, 0]]; J = np.r_[F[:, 1], F[:, 2], F[:, 0], F[:, 0], F[:, 1], F[:, 2]]
    A = sp.coo_matrix((np.ones(len(I)), (I, J)), shape=(n, n)).tocsr(); A.data[:] = 1.0
    deg = np.asarray(A.sum(1)).ravel(); Wm = sp.diags(1.0 / np.maximum(deg, 1)) @ A
    r = radial(V); fade = np.clip((r - 2.3) / 0.9, 0, 1); fade = fade * fade * (3 - 2 * fade)
    act = np.linalg.norm(D, axis=1) > 1e-6
    Ds = D.copy()
    for _ in range(iters):
        Ds = 0.5 * Ds + 0.5 * (Wm @ Ds); Ds *= fade[:, None]
    m0 = np.linalg.norm(D, axis=1); m1 = np.linalg.norm(Ds, axis=1)
    N = vnormals(V, F)
    mag = np.maximum(m1, 0.0); Dn = N * mag[:, None]          # push along the ORIGINAL smooth normal direction
    Dn = 0.5 * Dn + 0.5 * Ds
    for _ in range(8):
        Dn = 0.5 * Dn + 0.5 * (Wm @ Dn); Dn *= fade[:, None]
    a["v"] = (V + Dn).astype(a["v"].dtype); np.savez(out_npz, **a)
    print(f"raw max {m0.max():.3f}  smoothed max {np.linalg.norm(Dn, axis=1).max():.3f} mm, moved {np.count_nonzero(np.linalg.norm(Dn,axis=1)>1e-3)} verts")


def grow_hidden(src, dst, weak_glob, sigma=1.6, iters=25, front=(0.0, -1.0, 0.0)):
    """Owner 2026-12-11 "should look same front but all should be strong enough": grow ONLY surfaces that do not face
    the front camera (n . front < 0.25, soft fade), never the wand tunnel (fade 2.3..3.2 mm from the axis); growth
    magnitude Laplacian-smoothed, applied along Laplacian-smoothed normals -> clay-like, no spikes."""
    import scipy.sparse as sp
    z = dict(np.load(src)); V = z["v"].astype(float); F = z["f"]; n = len(V)
    I = np.r_[F[:, 0], F[:, 1], F[:, 2], F[:, 1], F[:, 2], F[:, 0]]; J = np.r_[F[:, 1], F[:, 2], F[:, 0], F[:, 0], F[:, 1], F[:, 2]]
    A = sp.coo_matrix((np.ones(len(I)), (I, J)), shape=(n, n)).tocsr(); A.data[:] = 1.0
    Wm = sp.diags(1.0 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    N = vnormals(V, F)
    for _ in range(6):
        N = Wm @ N; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-30
    fd = N @ np.asarray(front); hide = np.clip((0.25 - fd) / 0.35, 0, 1); hide = hide * hide * (3 - 2 * hide)
    r = radial(V); tun = np.clip((r - 2.3) / 0.9, 0, 1); tun = tun * tun * (3 - 2 * tun)
    mask = hide * tun
    tree = cKDTree(V); mag = np.zeros(n)
    for fn in sorted(glob.glob(weak_glob)):
        for x, y, zz, sec in np.load(fn)[:, :4]:
            if sec >= TARGET:
                continue
            d0 = 2 * np.sqrt(sec / np.pi); d1 = 2 * np.sqrt(TARGET / np.pi)
            p = np.array([x, y, zz]); delta = (d1 - d0) * 1.2          # mostly one side (the hidden side)
            idx = np.array(tree.query_ball_point(p, 3 * sigma))
            if len(idx):
                w = np.exp(-(np.linalg.norm(V[idx] - p, axis=1) / sigma) ** 2)
                mag[idx] = np.maximum(mag[idx], delta * w)
    for _ in range(iters):
        mag = 0.5 * mag + 0.5 * (Wm @ mag)
    mag *= mask
    z["v"] = (V + N * mag[:, None]).astype(z["v"].dtype); np.savez(dst, **z)
    front_moved = np.abs(mag[fd < -0.5]).max(initial=0)
    print(f"grew {np.count_nonzero(mag > 1e-3)} verts, max {mag.max():.3f} mm; max on front-facing surface {front_moved:.4f} mm")


def wand_clearance_fade(V, cand, staff="work/staff_a19b.npz", keep=0.6, fade_w=0.6):
    """0 for figure vertices within `keep` mm of anything the wand touches on its way in (A slides down 40..0 mm along
    the axis, B up 12..0 mm: same paths as a19_fit.py), rising to 1 at keep+fade_w."""
    s = np.load(staff); pts = []
    for p, travel, sign in (("A", 40.0, 1.0), ("B", 12.0, -1.0)):
        P = s[p + "_v"]; F = s[p + "_f"]
        P = np.vstack([P, P[F].mean(1)])                                   # vertices + face centres (denser)
        near = cKDTree(V[cand]).query(P, distance_upper_bound=25)[0] < 25
        P = P[near]
        for d in np.arange(0, travel + 0.01, 0.5):
            pts.append(P + AX * d * sign)
    T = cKDTree(np.vstack(pts)); dist = T.query(V[cand])[0]
    f = np.clip((dist - keep) / fade_w, 0, 1); return f * f * (3 - 2 * f)


def grow_hidden2(src, dst, weak_glob, sigma=1.6, iters=25, front=(0.0, -1.0, 0.0)):
    """grow_hidden with the wand-path clearance instead of the tunnel radius."""
    import scipy.sparse as sp
    z = dict(np.load(src)); V = z["v"].astype(float); F = z["f"]; n = len(V)
    I = np.r_[F[:, 0], F[:, 1], F[:, 2], F[:, 1], F[:, 2], F[:, 0]]; J = np.r_[F[:, 1], F[:, 2], F[:, 0], F[:, 0], F[:, 1], F[:, 2]]
    A = sp.coo_matrix((np.ones(len(I)), (I, J)), shape=(n, n)).tocsr(); A.data[:] = 1.0
    Wm = sp.diags(1.0 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    N0 = vnormals(V, F); N = N0.copy()
    for _ in range(3):
        N = Wm @ N; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-30
    N[(N * N0).sum(1) < 0.5] = N0[(N * N0).sum(1) < 0.5]                  # rims: keep the true normal
    fd = N0 @ np.asarray(front); hide = np.clip((0.25 - fd) / 0.35, 0, 1); hide = hide * hide * (3 - 2 * hide)
    tree = cKDTree(V); mag = np.zeros(n)
    for fn in sorted(glob.glob(weak_glob)):
        for x, y, zz, sec in np.load(fn)[:, :4]:
            if sec >= TARGET:
                continue
            d0 = 2 * np.sqrt(sec / np.pi); d1 = 2 * np.sqrt(TARGET / np.pi)
            p = np.array([x, y, zz]); delta = (d1 - d0) * 1.2
            idx = np.array(tree.query_ball_point(p, 3 * sigma))
            if len(idx):
                w = np.exp(-(np.linalg.norm(V[idx] - p, axis=1) / sigma) ** 2)
                mag[idx] = np.maximum(mag[idx], delta * w)
    for _ in range(iters):
        mag = 0.5 * mag + 0.5 * (Wm @ mag)
    cand = np.flatnonzero(mag > 1e-4)
    clr = np.ones(n); clr[cand] = wand_clearance_fade(V, cand)
    mag *= hide * clr
    z["v"] = (V + N * mag[:, None]).astype(z["v"].dtype); np.savez(dst, **z)
    print(f"grew {np.count_nonzero(mag > 1e-3)} verts, max {mag.max():.3f} mm; on front-facing surface (n.front>0.5) max {mag[fd > 0.5].max(initial=0):.4f} mm; "
          f"verts held back by the wand path {np.count_nonzero(clr[cand] < 0.5)}")


def ream(src, dst, r_min=2.25, t_lo=-40.0, t_hi=-1.0):
    """Wand tunnels: every wall point closer than r_min to the axis moves straight out to r_min (rod r 2.0 -> even
    0.25 mm clearance; the Tripo tunnel had 383 points under 0.10 mm, min 0.015, a print would jam)."""
    z = dict(np.load(src)); V = z["v"].astype(float)
    d = V - C0; t = d @ AX; rv_ = d - np.outer(t, AX); r = np.linalg.norm(rv_, axis=1)
    m = (t > t_lo) & (t < t_hi) & (r < r_min) & (r > 1e-6)
    V[m] = C0 + np.outer(t[m], AX) + rv_[m] * (r_min / r[m])[:, None]
    z["v"] = V.astype(z["v"].dtype); np.savez(dst, **z)
    print(f"reamed {int(m.sum())} vertices to r {r_min} (max move {(r_min - r[m]).max(initial=0):.3f} mm)")


def knuckle(src, dst, p, grow=0.6, sigma=1.5, iters=20):
    """Index-finger wall over the upper tunnel (0.2 mm from the tunnel at one point): smooth outward bump `grow` mm,
    Gaussian `sigma`, Laplacian-smoothed, wand path kept clear (wand_clearance_fade)."""
    import scipy.sparse as sp
    z = dict(np.load(src)); V = z["v"].astype(float); F = z["f"]; n = len(V)
    I = np.r_[F[:, 0], F[:, 1], F[:, 2], F[:, 1], F[:, 2], F[:, 0]]; J = np.r_[F[:, 1], F[:, 2], F[:, 0], F[:, 0], F[:, 1], F[:, 2]]
    A = sp.coo_matrix((np.ones(len(I)), (I, J)), shape=(n, n)).tocsr(); A.data[:] = 1.0
    Wm = sp.diags(1.0 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    N0 = vnormals(V, F); N = N0.copy()
    for _ in range(3):
        N = Wm @ N; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-30
    mag = grow * np.exp(-(np.linalg.norm(V - np.asarray(p), axis=1) / sigma) ** 2)
    mag[mag < 1e-4] = 0
    for _ in range(iters):
        mag = 0.5 * mag + 0.5 * (Wm @ mag)
    cand = np.flatnonzero(mag > 1e-4); clr = np.ones(n); clr[cand] = wand_clearance_fade(V, cand, keep=0.3, fade_w=0.4)
    mag *= clr
    z["v"] = (V + N * mag[:, None]).astype(z["v"].dtype); np.savez(dst, **z)
    print(f"knuckle: {np.count_nonzero(mag > 1e-3)} verts, max {mag.max():.3f} mm")
