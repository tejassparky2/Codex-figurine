"""color_r1b: trace a crease on her torso chart (intelligent scissors on the relief, inside a corridor round hand anchors),
return it as a smooth 3D polyline on the surface.
trace(ch, relief_face, anchors [(theta deg, z), ...], corridor_mm, sigma_mm, V, F) -> P (n, 3), path_px (m, 2)"""
import numpy as np
from scipy.ndimage import gaussian_filter1d, distance_transform_edt
from skimage.graph import route_through_array

DTH, DZ = 0.4, 0.12


def roll(ch):
    """chart columns re-indexed so column 0 = theta 0 and theta runs 0..360 (her left side, back, her right side, front)"""
    k = int(round(180 / DTH))
    out = dict(ch)
    for key in ("ids", "r"):
        out[key] = np.roll(ch[key], -k, axis=1)
    out["th"] = np.arange(0, 360, DTH)
    return out


def px(ch, th, z):
    return int(round((165.0 - z) / DZ)), int(round((th % 360) / DTH))


def surface_point(ch, i, j):
    t = np.radians(ch["th"][j]); a = np.asarray(ch["axis"])[i]
    return np.array([a[0] + ch["r"][i, j] * np.cos(t), a[1] + ch["r"][i, j] * np.sin(t), ch["z"][i]])


def trace(ch, rface, anchors, corridor=0.8, sigma=0.4, R=15.0, kcost=6.0):
    ids = ch["ids"]; ok = ids >= 0
    rel = np.zeros(ids.shape); rel[ok] = rface[ids[ok]]
    cost = np.clip(1.0 + kcost * np.nan_to_num(rel), 0.05, 4.0)
    cost[~ok] = 1e6
    # corridor round the anchor polyline (in mm: theta px ~ R * 0.4 deg, z px 0.12 mm)
    A = np.array([px(ch, t, z) for t, z in anchors], float)
    sx = np.radians(DTH) * R; sz = DZ
    mask = np.ones(ids.shape, bool)
    seg = []
    for a, b in zip(A[:-1], A[1:]):
        n = int(max(abs(b - a)) * 2) + 2
        seg.append(np.linspace(a, b, n))
    seg = np.concatenate(seg).round().astype(int)
    seg = seg[(seg[:, 0] >= 0) & (seg[:, 0] < ids.shape[0]) & (seg[:, 1] >= 0) & (seg[:, 1] < ids.shape[1])]
    mask[seg[:, 0], seg[:, 1]] = False
    d = distance_transform_edt(mask, sampling=(sz, sx))
    cost[d > corridor] = 1e6
    path = []
    for a, b in zip(A[:-1].astype(int), A[1:].astype(int)):
        p, _ = route_through_array(cost, tuple(a), tuple(b), fully_connected=True, geometric=True)
        path += p if not path else p[1:]
    path = np.array(path)
    P = np.array([surface_point(ch, i, j) for i, j in path])
    good = np.isfinite(P).all(1)
    P = P[good]; path = path[good]
    # resample every 0.02 mm, smooth along the arc (ends pinned)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.arange(0, s[-1], 0.02)
    Q = np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1)
    G = gaussian_filter1d(Q, sigma / 0.02, axis=0, mode="nearest")
    e = np.minimum(t, t[-1] - t); w = np.clip(e / (2.5 * sigma), 0, 1); w = w * w * (3 - 2 * w)
    G = Q + w[:, None] * (G - Q)
    return G, path, float(np.linalg.norm(G - Q, axis=1).max())
