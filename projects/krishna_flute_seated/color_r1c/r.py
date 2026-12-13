"""krishna r1c common (copy of color_r1b/r.py; B1 = color_r1b/work inputs): color_r1 job/tools on path; WB = color_r1b/work; head frame helpers; 2D design -> SDF ->
conforming cut (face_trace.cut_split) -> relabel visible faces."""
import sys, json
from pathlib import Path
HB = Path(__file__).resolve().parent
R1 = HB.parent / "color_r1"
for p in (R1, R1 / "tools"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import numpy as np, job  # noqa
import relief as RL, hmap  # noqa
from scipy import ndimage as ndi
WB = HB / "work"; CK = HB / "check"; RD = HB / "renders"; B1 = HB.parent / "color_r1b/work"
SKIN, BLACK, WHITE, GOLD, YELLOW, GREEN = range(6)
h = job.head(); O, EU, EV, EN = h["origin"], h["right"], h["up"], h["normal"]
MI = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]; SC = job.s0()["scale"]


def abh(P):
    q = P - O
    return q @ EU, q @ EV, q @ EN


def load(p):
    z = dict(np.load(p))
    return z, z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)


def disk(r_px):
    k = int(round(r_px)); y, x = np.mgrid[-k:k + 1, -k:k + 1]
    return x * x + y * y <= k * k


def sdf(m, ppm):
    return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / ppm


def fnorm(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def vis_faces(V, F, g, ZT=0.25, ndot=-0.3):
    """faces whose centroid lies within ZT of the front-most surface at its pixel (incl. crest / grazing faces the
    id render missed) and that do not face away"""
    c = V[F].mean(1); x, y = hmap.to_px(g, c); W = g["W"]
    xi = np.round(x).astype(int); yi = np.round(y).astype(int)
    ok = (xi >= 0) & (yi >= 0) & (xi < W) & (yi < W)
    Hm = np.where(g["fid"] >= 0, g["h"], -1e9)
    Hd = ndi.grey_dilation(Hm, size=3)
    _, _, hc = abh(c)
    vis = np.zeros(len(F), bool)
    vis[ok] = hc[ok] >= Hd[yi[ok], xi[ok]] - ZT
    vis &= (fnorm(V, F) @ EN) > ndot
    seen = np.unique(g["fid"][g["fid"] >= 0]); vis[seen] = True
    return vis


def design_cut(z, S, g, region_f, region_v, tmin=0.06):
    """S: 2D SDF image (mm, <0 inside) on grid g.  Cut the mesh along S=0 for vertices in region_v; returns z (new
    arrays) and per-face mean SDF (nan outside)."""
    from face_trace import cut_split
    V = z["v"].astype(float); F = z["f"].astype(np.int64)
    sv = np.full(len(V), np.nan)
    sv[region_v] = hmap.sample(S, g, V[region_v])
    keys = [k for k in z if k not in ("v", "f") and np.ndim(z[k]) >= 1 and len(z[k]) == len(F)]
    V2, F2, arrs, ncut = cut_split(V, F, sv, [z[k] for k in keys] + [region_f], tmin=tmin)
    for k, a in zip(keys, arrs[:len(keys)]):
        z[k] = a
    z["v"] = V2.astype(np.float32); z["f"] = F2.astype(np.int32)
    s2 = np.full(len(V2), np.nan); s2[:len(V)] = sv
    # new vertices lie on S=0 (cut points)
    s2[len(V):] = 0.0
    fm = np.nanmean(np.where(np.isfinite(s2[F2]), s2[F2], np.nan), 1)
    return z, fm, arrs[-1].astype(bool), int(ncut)
