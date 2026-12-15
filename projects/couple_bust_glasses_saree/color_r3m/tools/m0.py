"""m0.py: shared helpers of r3m (eye frames of the r3k specs, eyeball faces, the lash patch)."""
import sys, json
from pathlib import Path
import numpy as np
from matplotlib.path import Path as MP
from scipy.spatial import cKDTree
J = Path(__file__).resolve().parents[2]; ROOT = J.parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "qa")); sys.path.insert(0, str(ROOT))
import lash_shelf as LS  # noqa: E402
FR = json.load(open(J / "color_r1/work/frames.json"))["bride"]
SPEC = {k: json.load(open(J / f"color_r3k/tools/k4_eye_{k}.json")) for k in ("l", "r")}
import os
BAND = float(os.environ.get("BAND", 0.35))      # lid strip above / around the designed lash that joins the patch, mm
WING = {"l": (np.array([-0.6, 0.33]), 0.8), "r": (np.array([1.5, 0.14]), 0.8)}       # outer wing direction (eye frame), length mm


def dense(pl, step=0.02):
    pl = np.asarray(pl, float); out = [pl[:1]]
    for a, b in zip(pl[:-1], pl[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / step))); out.append(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    return np.concatenate(out)


class Eye:
    def __init__(self, k):
        sp = SPEC[k]; cam = sp["camera"]; self.k = k
        self.o, self.R, self.U, self.N = (np.asarray(cam[q], float) for q in ("origin", "right", "up", "normal"))
        reg = {r["name"]: r for r in sp["regions"]}
        self.open = np.asarray(reg[f"{k}_opening"]["polygon"], float); self.lash = np.asarray(reg[f"{k}_lash"]["polygon"], float)
        cu, cl = dense(sp["control"]["upper"]), dense(sp["control"]["lower"])
        op = dense(np.vstack([self.open, self.open[:1]])); du = cKDTree(cu).query(op)[0]; dl = cKDTree(cl).query(op)[0]
        up = op[du < dl]; up = up[np.argsort(up[:, 0])]                         # splined upper lid line, sorted by x
        inner_right = (k == "l")                                               # viewer-left eye: inner corner at +x
        self.upper = up[::-1] if inner_right else up                           # from the INNER corner to the outer corner
        self.lower = op[du >= dl]
        d, L_ = WING[k]; d = d / np.linalg.norm(d); self.wing = self.upper[-1] + d * np.arange(0.02, L_ + 1e-9, 0.02)[:, None]; self.wing_len = L_
        self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.upper, axis=0), axis=1))]
        self.t_up = cKDTree(np.vstack([self.upper, self.wing])); self.t_lo = cKDTree(self.lower); self.t_lash = cKDTree(dense(np.vstack([self.lash, self.lash[:1]])))

    def xyz(self, P):
        q = P - self.o; return np.stack([q @ self.R, q @ self.U], 1), q @ self.N


def eyeball(E, V, F, L, C, thin):
    """Faces of the eyeball (white, and iris black inside the opening), never the lash."""
    xy, z = E.xyz(C); near = (np.abs(xy[:, 0]) < 7) & (np.abs(xy[:, 1]) < 4) & (np.abs(z) < 3)
    ins = np.zeros(len(F), bool); ins[near] = MP(E.open).contains_points(xy[near])
    return near & ((L == 2) | ((L == 1) & ins & ~thin & (z > -2.5)))


def patch(E, V, F, L, C, blade, eye):
    """The lash patch: thin blades + the lid strip from the upper lid line to 0.9 mm above the designed lash, wing included."""
    xy, z = E.xyz(C); near = (np.abs(xy[:, 0]) < 7) & (np.abs(xy[:, 1]) < 4) & (z > -1.5) & (z < 3); idx = np.flatnonzero(near); p = xy[idx]
    inl = MP(E.lash).contains_points(p); dl = E.t_lash.query(p)[0]; band = inl | (dl < BAND)
    du = E.t_up.query(p)[0]; dlo = E.t_lo.query(p)[0]; band &= du < dlo + 0.05          # the upper side only, never the lower lid rim
    m = np.zeros(len(F), bool); m[idx[band]] = True
    bl = np.zeros(len(F), bool); bl[blade] = True; bl &= near
    return (m | bl) & ~eye
