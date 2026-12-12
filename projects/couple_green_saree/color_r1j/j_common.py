"""r1j shared: inputs = r1h (groom_h1 / bride_h1 + their eye / frame masks), the r1h brow centres and the per-brow
height-map frame (hmap.Proj as r1h/s_brows2: camera along the area-weighted normal of the brow paint, half view
SIZES, 50 px/mm).  Nothing here writes outside color_r1j/.  Labels 0 skin 1 black 2 white 3 gold 4 green 5 red."""
import sys, json, importlib.util
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
J = Path(__file__).resolve().parent
JOBD = J.parent
R1H = JOBD / "color_r1h"
sys.path.insert(0, str(R1H))
import h_common as hc  # noqa: E402  (puts r1e/r1d/r6 tools on the path; hc.masks() is NOT used: it caches into r1h/work)
from h_common import r6, hmap, relief, r1e, rv  # noqa: E402
import h1_brows as h1  # noqa: E402
import s_brows2 as SB  # noqa: E402

WORK = J / "work"; REN = J / "renders"; CHK = J / "check"
for _d in (WORK, REN, CHK):
    _d.mkdir(exist_ok=True)
PPM = 50
SIZES = h1.SIZES
SKIN, BLACK = 0, 1


def _load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


csmooth = _load_mod("csmooth_r8", hc.ROOT / "projects/couple_gown_sherwani/color_r8/csmooth.py")


def load_in(who):
    z = hc.load(who, R1H / "work" / f"{who}_h1.npz")
    m = {"eye": np.load(R1H / "work" / f"{who}_h1_eye.npy"), "frame": np.load(R1H / "work" / f"{who}_h1_frame.npy")}
    assert len(m["eye"]) == len(z["f"])
    return z, m


def load_j(who, tag):
    z = hc.load(who, WORK / f"{who}_{tag}.npz")
    m = {"eye": np.load(WORK / f"{who}_{tag}_eye.npy"), "frame": np.load(WORK / f"{who}_{tag}_frame.npy")}
    return z, m


def save_j(who, tag, z, m, extra=None):
    hc.save(WORK / f"{who}_{tag}.npz", z, who)
    np.save(WORK / f"{who}_{tag}_eye.npy", m["eye"]); np.save(WORK / f"{who}_{tag}_frame.npy", m["frame"])
    for k, v in (extra or {}).items():
        np.save(WORK / f"{who}_{tag}_{k}.npy", v)


def brow_frames(who, z, m):
    """per side: centre c (r1h brow paint centroid), normal n, the r1h brow faces (old)."""
    cs = h1.centres(who, z, m)
    V, F, L = z["V"], z["f"], z["l"]
    N, ar = r6.normals(V, F)
    out = {}
    for side, v in cs.items():
        near = v["old"] & (L == BLACK) & ~m["eye"] & ~m["frame"]
        n = (N[near] * ar[near, None]).sum(0); n /= np.linalg.norm(n)
        out[side] = dict(c=v["c"], n=n, old=v["old"])
    return out


def proj(z, m, who, c, n, hide_frame=True):
    V, F = z["V"], z["f"]
    rb, half = SIZES[who]
    cen = V[F].mean(1)
    sel = r6.ball(V, F, c, half * 2.2, cen)
    if hide_frame:
        sel = sel & ~m["frame"]
    return hmap.Proj(V, F, c, n, [0, 0, 1], half, PPM, sel), sel
