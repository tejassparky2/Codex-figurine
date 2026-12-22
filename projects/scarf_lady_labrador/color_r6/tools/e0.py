"""e0.py: r6 port of couple_bust_glasses_saree/color_r3m/tools/m0.py (frame, eyeball faces, lash patch) for the scarf lady.
Frame per eye = the retouch view of color_r5b/tools/rt6_eyes.json (centre, yaw 15.8, elev -12.5); opening polygon = its
"white almond = the sculpted opening", lash polygon = its "upper lash = the sculpted bead".  k: "l" = viewer-left = HER RIGHT eye."""
import sys, json, os
from pathlib import Path
import numpy as np
from matplotlib.path import Path as MP
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
J = Path(__file__).resolve().parents[2]; ROOT = J.parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "qa")); sys.path.insert(0, str(ROOT))
import lash_shelf as LS  # noqa: E402
from qa_az import render as RD  # noqa: E402
RT = json.load(open(J / "color_r5b/tools/rt6_eyes.json"))
BAND = float(os.environ.get("BAND", 0.35)); WINGLEN = float(os.environ.get("WING", 0.5)); TOL = float(os.environ.get("TOL", 0.12))
EYE3D = {"l": [-36.84, -38.78, 120.86], "r": [-27.55, -35.46, 124.11]}
_d, _s, _u = RD.basis(RD.view_dir(15.8, -12.5))
FR = {"origin": (0.5 * (np.array(EYE3D["l"]) + np.array(EYE3D["r"]))).tolist(), "right": _s.tolist(), "up": _u.tolist(), "normal": (-_d).tolist(),
      "interocular_mm": float(np.linalg.norm(np.array(EYE3D["l"]) - np.array(EYE3D["r"]))), "eye_l_3d": EYE3D["l"], "eye_r_3d": EYE3D["r"]}


def dense(pl, step=0.02):
    pl = np.asarray(pl, float); out = [pl[:1]]
    for a, b in zip(pl[:-1], pl[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / step))); out.append(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    return np.concatenate(out)


def _spec(k):
    w = "right" if k == "l" else "left"; g = lambda s: next(r for r in RT if r["name"].startswith(f"her {w} eye") and s in r["name"])
    return g("white almond"), g("upper lash")


SPEC = {}


class Eye:
    def __init__(self, k):
        al, la = _spec(k); self.k = k; self.o = np.asarray(al["view"][:3], float); self.R, self.U, self.N = _s, _u, -_d
        self.open = np.asarray(al["poly"], float); self.lash = np.asarray(la["poly"], float)
        P = self.open; i0, i1 = int(np.argmin(P[:, 0])), int(np.argmax(P[:, 0])); n = len(P)
        ch = lambda a, b: P[[(a + j) % n for j in range((b - a) % n + 1)]]
        c1, c2 = ch(i0, i1), ch(i1, i0)[::-1]; up, lo = (c1, c2) if c1[:, 1].mean() > c2[:, 1].mean() else (c2, c1)
        sm = lambda c: np.vstack([c[:1], gaussian_filter1d(dense(c), 8, axis=0, mode="nearest")[1:-1], c[-1:]])
        up, lo = sm(up), sm(lo)                                             # both sorted by x ascending
        self.upper = up[::-1] if k == "l" else up                           # from the INNER corner (towards the nose) to the outer corner
        self.lower = lo
        t = self.upper[-1] - self.upper[-25]; t /= np.linalg.norm(t); self.wing = self.upper[-1] + t * np.arange(0.02, WINGLEN + 1e-9, 0.02)[:, None]; self.wing_len = WINGLEN
        self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.upper, axis=0), axis=1))]
        self.t_up = cKDTree(np.vstack([self.upper, self.wing])); self.t_lo = cKDTree(self.lower); self.t_lash = cKDTree(dense(np.vstack([self.lash, self.lash[:1]])))
        self.ext = OUTER.get(k, 0.0)                                        # r6c: the comb runs on past the outer corner (her right eye: 4-5 teeth)
        if self.ext > 0: self.t_lash = cKDTree(np.vstack([dense(np.vstack([self.lash, self.lash[:1]])), self.upper[-1] + t * np.arange(0.02, self.ext + 1e-9, 0.02)[:, None]]))
        allp = np.vstack([self.open, self.lash]); SPEC[k] = {"regions": [{"box": [allp[:, 0].min() - 1.0, allp[:, 0].max() + 1.0, allp[:, 1].min() - 0.6, allp[:, 1].max() + 0.9]}]}

    def xyz(self, P):
        q = P - self.o; return np.stack([q @ self.R, q @ self.U], 1), q @ self.N


THK = float(os.environ.get("THK", 0.9)); VT = float(os.environ.get("VT", 0)); OUTER = {"l": float(os.environ.get("OUTER_L", 0)), "r": float(os.environ.get("OUTER_R", 0))}     # r6: her comb teeth are beads up to ~0.9 mm thick (the bust's were < 0.40 blades)


def thin_all(em, V, F, C, eyes, thk=None, rb=4.5):
    """Every face near an eye whose inward ray leaves the mesh within thk mm (comb teeth, blades), + faces turned away from the face front (tooth undersides)."""
    thk = THK if thk is None else thk
    near = np.flatnonzero(np.min([np.linalg.norm(C - np.asarray(e), axis=1) for e in eyes], 0) < rb)
    n = np.cross(V[F[near, 1]] - V[F[near, 0]], V[F[near, 2]] - V[F[near, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    pr, di = em.cast(C[near] - 0.003 * n, -n); t = np.zeros(len(F), bool); t[near[(np.where(pr >= 0, di, np.inf) < thk) | (n @ (-_d) < -0.1)]] = True
    if VT > 0:      # r6b: OVERHANG test = thickness along the face-front direction (a rim face's own normal runs lengthwise through the lip and reads thick)
        pr, di = em.cast(C[near] - 0.003 * n, np.repeat(_d[None], len(near), 0)); t[near[np.where(pr >= 0, di, np.inf) < VT]] = True
    return t


def eyeball(E, V, F, L, C, thin):
    """Faces of the eyeball (white, and black inside the opening), never a thin comb tooth or its underside.
    TRIED, FAILED on her: a sphere fit (r 1.5 / 2.4 mm, holes) and a quadric base fitted to the lower white (ate the eyeball)."""
    xy, z = E.xyz(C); near = (np.abs(xy[:, 0]) < 7) & (np.abs(xy[:, 1]) < 4) & (np.abs(z) < 3)
    ins = np.zeros(len(F), bool); ins[near] = MP(E.open).contains_points(xy[near])
    return near & ~thin & ((L == 2) | ((L == 1) & ins & (z > -2.5)))


def patch(E, V, F, L, C, blade, eye, thin=None):
    xy, z = E.xyz(C); near = (np.abs(xy[:, 0]) < 7) & (np.abs(xy[:, 1]) < 4) & (z > -1.5) & (z < 3); idx = np.flatnonzero(near); p = xy[idx]
    inl = MP(E.lash).contains_points(p); dl = E.t_lash.query(p)[0]; band = inl | (dl < BAND)
    du = E.t_up.query(p)[0]; dlo = E.t_lo.query(p)[0]; band &= du < dlo + 0.05          # the upper side only, never the lower lid rim
    if thin is not None:                                                                # r6: + every thin / underside face over the opening or within 0.8 mm of the bead, clear of the lower lid rim
        band |= thin[idx] & (MP(E.open).contains_points(p) | (dl < 0.8)) & ((dlo > 0.25) if VT <= 0 else (p[:, 1] - np.interp(p[:, 0], E.lower[:, 0], E.lower[:, 1]) > np.where(((-1 if E.k == 'l' else 1) * (p[:, 0] - E.upper[-1][0]) > -1.3) & (E.ext > 0), -0.6, 0.08)))   # r6c: in the outer 1.3 mm the upper teeth hang over the lower lid line   # r6b: at the outer corner the teeth hang within 0.25 mm of the lower lid line
    m = np.zeros(len(F), bool); m[idx[band]] = True
    bl = np.zeros(len(F), bool); bl[blade] = True; bl &= near
    return (m | bl) & ~eye
