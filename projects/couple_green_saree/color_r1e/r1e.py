"""r1e shared helpers on top of r1d.py: face-mask transfer between meshes (point-in-triangle nearest), crop sheets
(grey sculpt next to flat colours) and before/after pairs.  Labels 0 skin 1 black 2 white 3 gold 4 green 5 red."""
import sys, os
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "color_r1d"))
import r1d, rv  # noqa
from r1d import load, save, frame, to_part  # noqa
R1D = os.path.join(H, "..", "color_r1d")


def areas(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)


def transfer(SV, SF, Sval, V, F, k=8, sel=None):
    """value of the source face that contains (nearest, point-in-triangle) each target face centroid."""
    SC = SV[SF].mean(1)
    idx = np.arange(len(F)) if sel is None else np.flatnonzero(sel)
    P = V[F[idx]].mean(1)
    dd, jj = cKDTree(SC).query(P, k=k)
    out = Sval[jj[:, 0]].copy(); best = np.full(len(idx), np.inf)
    for kk in range(k):
        t = jj[:, kk]; A0, B0, C0 = SV[SF[t, 0]], SV[SF[t, 1]], SV[SF[t, 2]]
        n = np.cross(B0 - A0, C0 - A0); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        dist = np.abs(((P - A0) * n).sum(1)); Pp = P - ((P - A0) * n).sum(1)[:, None] * n
        v0, v1, v2 = B0 - A0, C0 - A0, Pp - A0
        d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
        den = np.maximum(d00 * d11 - d01 * d01, 1e-18); vv = (d11 * d20 - d01 * d21) / den; ww = (d00 * d21 - d01 * d20) / den
        inside = np.minimum(np.minimum(1 - vv - ww, vv), ww) > -1e-3
        sc = np.where(inside, dist, np.inf); b = sc < best; best[b] = sc[b]; out[b] = Sval[t[b]]
    if sel is None:
        return out
    full = np.zeros(len(F), Sval.dtype); full[idx] = out
    return full


def row(t):
    w = sum(x.width for x in t); h = max(x.height for x in t)
    o = Image.new("RGB", (w, h), (255, 255, 255)); x0 = 0
    for x in t:
        o.paste(x, (x0, 0)); x0 += x.width
    return o


def col(r):
    w = max(x.width for x in r); h = sum(x.height for x in r)
    o = Image.new("RGB", (w, h), (255, 255, 255)); y0 = 0
    for x in r:
        o.paste(x, (0, y0)); y0 += x.height
    return o


def ba_face(lkA, lkB, who, views, half=5.0, W=500, ab=(0.0, 0.5)):
    """before/after face-frame crops: per view one row grey | before | after (W px over 2*half mm)."""
    import ffcam
    o, eu, ev, en, _ = frame(who)
    rows = []
    for (y, e) in views:
        c = ffcam.cam(o, eu, ev, en, ab, half, W, yaw=y, elev=e, fov_deg=4.0)
        rows.append(row([rv.label(ffcam.shot(lkB, c, mode="grey"), f"grey y{y:+d} e{e:+d}"),
                         rv.label(ffcam.shot(lkA, c, mode="flat"), f"BEFORE y{y:+d} e{e:+d}"),
                         rv.label(ffcam.shot(lkB, c, mode="flat"), f"AFTER y{y:+d} e{e:+d}")]))
    return col(rows)


def ba_world(lkA, lkB, p, half, views, W=500):
    rows = []
    for (y, e) in views:
        rows.append(row([rv.label(lkB.shot(p, half, y, e, W, mode="grey")[0], f"grey y{y} e{e}"),
                         rv.label(lkA.shot(p, half, y, e, W, mode="flat")[0], f"BEFORE y{y} e{e}"),
                         rv.label(lkB.shot(p, half, y, e, W, mode="flat")[0], f"AFTER y{y} e{e}")]))
    return col(rows)
