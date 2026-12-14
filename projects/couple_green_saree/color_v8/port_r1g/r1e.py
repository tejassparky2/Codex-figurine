"""port_r1g shim for the r1g scripts (coordinator 2026-12-14: PORT, NOT INVENT): the same API as color_r1e/r1e.py
(load / save / frame / areas / r1d.ROOT) on the color_v8 whole-couple npz (keys v f l person protect parent).
  load: V = v (whole coords, no turn), cap = every face OUTSIDE this person's head ball (never cut / labelled),
        src = original face id (person / protect / parent are rebuilt from it on save)
  frame: color_v8 work/frames.json (o, right, up, normal)"""
import sys, os, json, types
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
V8 = H.parent
JOBD = V8.parent
ROOT = JOBD.parents[1]
for p in (ROOT, ROOT / "scripts", JOBD / "color_r1", JOBD / "color_r1" / "face"):
    sys.path.insert(0, str(p))
r1d = types.SimpleNamespace(ROOT=ROOT)
PID = {"groom": 0, "bride": 1}
HEAD_R = 13.0
_ORIG = {}


def _who(who):
    """q4 (2026-12-14, groom eyes): env PORT_WHO overrides the person the r1g scripts hard-code ("bride")."""
    return os.environ.get("PORT_WHO", who)


def glasses_faces(V, F, L):
    """q4: his glasses frame on any later mesh = black faces nearer to the s4 glasses surface (work/glasses.npz faces
    of glasses_glasses.npy, sampled at vertices + centroids) than to its non-glasses surface, within 0.05 mm."""
    from scipy.spatial import cKDTree
    g = np.load(V8 / "work" / "glasses.npz"); gm = np.load(V8 / "work" / "glasses_glasses.npy").astype(bool)
    gv = g["v"].astype(float); gf = g["f"].astype(np.int64)
    o = frame("groom")[0]; gc = gv[gf].mean(1); near = np.linalg.norm(gc - o, axis=1) < 16
    def pts(m):
        f_ = gf[m]; return np.r_[gc[m], gv[np.unique(f_.ravel())]]
    tg, tn = cKDTree(pts(near & gm)), cKDTree(pts(near & ~gm))
    c = V[F].mean(1); cand = np.flatnonzero((np.linalg.norm(c - o, axis=1) < 16) & (L == 1))
    dg, _ = tg.query(c[cand]); dn, _ = tn.query(c[cand])
    out = np.zeros(len(F), bool); out[cand[(dg < dn) & (dg < 0.05)]] = True
    return out


def frame(who):
    who = _who(who)
    fr = json.load(open(V8 / "work" / "frames.json"))[who]
    return (np.asarray(fr["origin"], float), np.asarray(fr["right"], float), np.asarray(fr["up"], float),
            np.asarray(fr["normal"], float), float(fr["interocular_mm"]))


def areas(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)


def load(path, who):
    who = _who(who)
    z = dict(np.load(path))
    V = z["v"].astype(float); F = z["f"].astype(np.int64)
    o = frame(who)[0]
    head = (z["person"] == PID[who]) & (np.linalg.norm(V[F].mean(1) - o, axis=1) < HEAD_R)
    _ORIG.clear(); _ORIG.update({k: z[k] for k in ("person", "protect", "parent") if k in z})
    z["V"] = V; z["cap"] = ~head; z["src"] = np.arange(len(F), dtype=np.int64)
    if who == "groom" and os.environ.get("PORT_GLASSES_CAP", "1") == "1":     # q4: never cut / label his frame
        gl = glasses_faces(V, F, z["l"].astype(np.int64)); z["cap"] = z["cap"] | gl; z["glasses"] = gl
        print(f"r1e: groom glasses frame faces capped: {int(gl.sum())}", flush=True)
    return z


def save(path, z, who):
    src = np.asarray(z["src"], np.int64)
    out = dict(v=np.asarray(z["V"], np.float32), f=np.asarray(z["f"], np.int32), l=np.asarray(z["l"], np.uint8))
    for k, a in _ORIG.items():
        out[k] = a[src]
    np.savez(path, **out)
