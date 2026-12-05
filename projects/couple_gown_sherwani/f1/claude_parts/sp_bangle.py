"""Small parts: a bangle stack (rings round a wrist), traced on the sculpt.
  1. axis: line-complex fit of the face normals round the anchor (revaxis.fit_limb: every normal line of a surface of
     revolution meets its axis), radius = the stack's.
  2. row profile along the axis (first-hit faces = the surface seen from the axis): median radius, coverage, and the
     area of END-WALL faces (normal along +-axis).  The stack runs from the anchor's row out to the first row on
     each side where an outward wall stands and the radius drops behind it (internal grooves between bangles have
     walls too, but the radius does not drop), or to where the surface stops (a glue cap).
  3. each end wall: plane fitted to its faces (area-weighted normal, median offset); the cut runs m mm outside the
     plane (m = the wall's own spread), so the whole wall is gold and the boundary lies on the arm at the wall's foot.
  4. paint gold: the piece inside both walls, within r_stack + 0.4 mm of the axis, connected to the anchor.
run(d, feat, log) -> d, info"""
import numpy as np
import r6, revaxis, cyl, field


def profile(t, th, r, A, nd, fh, cap, t0, rr, half=5.0, dt=0.1):
    rows = []
    for tt in np.arange(t0 - half, t0 + half, dt):
        m = fh & (t >= tt) & (t < tt + dt)
        w = (t >= tt) & (t < tt + dt) & (np.abs(nd) > 0.7) & (r < 1.6 * rr) & ~cap
        if m.sum() < 5:
            rows.append((tt, 0, 0.0, np.nan, A[w & (nd > 0)].sum(), A[w & (nd < 0)].sum()))
            continue
        cov = len(np.unique(np.floor((th[m] + np.pi) / np.radians(10)))) / 36
        rows.append((tt, int(m.sum()), cov, float(np.median(r[m])), A[w & (nd > 0)].sum(), A[w & (nd < 0)].sum()))
    return np.array(rows, float)


def find_end(P, k0, step, r_stack, wall_col, log=None):
    """scan rows from k0 in direction step; returns (row index of the end, 'wall' | 'open')."""
    n = len(P)
    k = k0
    while 0 <= k + step < n:
        k += step
        if P[k, 2] < 0.45:                       # the surface stops (glue cap / nothing): open end
            return k - step, "open"
        wall = P[max(0, min(k, k + step)):max(k, k + step) + 1, wall_col].sum()
        if wall > 1.0:
            kb = k + 3 * step
            if 0 <= kb < n:
                drop = (not np.isfinite(P[kb, 3])) or P[kb, 3] < r_stack - 0.2 or P[kb, 2] < 0.8
                if drop:
                    return k, "wall"
    return k, "open"


def detect(d, at, log=print, R0=2.5):
    V, F = d["v"], d["f"]; cen = V[F].mean(1); N, A = r6.normals(V, F)
    cap = d["cap"]
    at = np.asarray(at, float)
    a, dd, rr, inf = revaxis.fit_limb(cen, N, A, at, ~cap, R0=R0, log=None)
    ax = cyl.Axis(a, dd, rr); t, th, r = ax.coords(cen); t0 = float((at - a) @ dd)
    fh = revaxis.first_hit(t, th, r, 0.05, np.radians(5), 0.15) & (r < 2 * rr) & ~cap
    nd = N @ dd
    P = profile(t, th, r, A, nd, fh, cap, t0, rr)
    k0 = int(np.argmin(np.abs(P[:, 0] + 0.05 - t0)))
    near = np.abs(P[:, 0] - t0) < 0.6
    r_stack = float(np.nanmedian(P[near, 3]))
    k_lo, kind_lo = find_end(P, k0, -1, r_stack, 5)
    k_hi, kind_hi = find_end(P, k0, +1, r_stack, 4)
    info = dict(axis_a=a.round(3).tolist(), axis_d=dd.round(4).tolist(), r_axis=round(rr, 3), axis_inliers=inf["inliers"],
                r_stack=round(r_stack, 3), ends=[[round(P[k_lo, 0] - t0, 2), kind_lo], [round(P[k_hi, 0] - t0, 2), kind_hi]])
    walls = []
    for k, kind, sgn in ((k_lo, kind_lo, -1), (k_hi, kind_hi, +1)):
        tc = P[k, 0] + 0.05
        if kind == "wall":
            w = (np.abs(t - tc) < 0.3) & (sgn * nd > 0.7) & (r < r_stack + 0.5) & ~cap
            u = (N[w] * A[w, None]).sum(0); u /= np.linalg.norm(u)
            e = (cen[w] - a) @ u
            off = float(np.median(e))
            res = np.abs(e - off)
            m = float(np.percentile(res, 90)) + 0.02
            walls.append(dict(u=u, off=off, m=m, kind="wall", faces=int(w.sum()), area=round(float(A[w].sum()), 2),
                              tilt_deg=round(float(np.degrees(np.arccos(abs(u @ dd)))), 1)))
        else:                                    # open end: a plane across the axis 0.3 mm past the last row
            u = sgn * dd; off = float(((a + (tc + sgn * 0.3) * dd) - a) @ u)
            walls.append(dict(u=u, off=off, m=0.0, kind="open"))
    info["walls"] = [{k: (v.round(3).tolist() if isinstance(v, np.ndarray) else (round(v, 3) if isinstance(v, float) else v))
                      for k, v in w.items()} for w in walls]
    return ax, t0, r_stack, walls, info, P


def run(d, feat, log=print):
    at = np.asarray(feat["at"], float)
    ax, t0, r_stack, walls, info, P = detect(d, at, log, R0=feat.get("axis_r", 2.5))
    V, F = d["v"], d["f"]; cen = V[F].mean(1)
    tv, thv, rv = ax.coords(V)
    r_cap = r_stack + feat.get("r_margin", 0.4) + 0.3
    s = np.full(len(V), -np.inf)
    for w in walls:
        s = np.maximum(s, (V - ax.a) @ w["u"] - w["off"] - w["m"])
    s = np.maximum(s, rv - r_cap)
    tc, _, rc = ax.coords(cen)
    lo = min(P[0, 0], t0 - 6); hi = max(P[-1, 0], t0 + 6)
    NAMES = {"skin": 0, "black": 1, "white": 2, "gold": 3, "purple": 4}
    frm = [NAMES.get(x, x) for x in feat.get("from", ["skin", "gold"])]   # a sleeve / hand of another colour fused
    cand = (rc < r_cap + 0.6) & (tc > lo) & (tc < hi) & ~d["cap"] & ~d["protect"] & np.isin(d["l"], frm)  # to the stack stays
    # faces far outside both walls never change (the cut only needs a band round the stack)
    band = np.full(len(F), True)
    for w in walls:
        band &= ((cen - ax.a) @ w["u"] - w["off"]) < 1.0
    cand &= band
    d, pinfo, inside = field.paint(d, s, cand, r6.GOLD, None, keep_comp_at=at, log=log)
    info.update(pinfo)
    log(f"    bangles {feat['id']}: {info}")
    return d, info
