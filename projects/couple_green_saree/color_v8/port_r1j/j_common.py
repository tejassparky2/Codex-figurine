"""r1j shared: inputs = r1h (groom_h1 / bride_h1 + their eye / frame masks), the r1h brow centres and the per-brow
height-map frame (hmap.Proj as r1h/s_brows2: camera along the area-weighted normal of the brow paint, half view
SIZES, 50 px/mm).  Nothing here writes outside color_r1j/.  Labels 0 skin 1 black 2 white 3 gold 4 green 5 red."""
import sys, json, importlib.util
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
J = Path(__file__).resolve().parent
JOBD = J.parents[1]            # PORT: port_r1j sits in color_v8/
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


# ---------------- PORT (color_v8, 2026-12-14, coordinator: "PORT, NOT INVENT"): v8 loader + v8 head frames ----------
# The r1j chain runs unchanged on the v8 whole-couple npz: hc.load / hc.save / hc.frame / hc.abh are replaced so that
# V = v8 whole coords (no turn), cap = every face outside this person's head ball, src = original face id (person /
# protect / parent rebuilt from it on save), frame = color_v8/work/frames.json.  Masks: eye = PORT_EYE_<WHO> .npy
# (per face of the input), frame = his glasses (s4frame of color_v8/work/s4e8.npz, nearest centroid).
import os
V8 = J.parent
PID = {"groom": 0, "bride": 1}
_ORIG = {}


def _frame(who):
    fr = json.load(open(V8 / "work" / "frames.json"))[who]
    return (np.asarray(fr["origin"], float), np.asarray(fr["right"], float), np.asarray(fr["up"], float),
            np.asarray(fr["normal"], float), float(fr["interocular_mm"]))


def _abh(who, P):
    o, eu, ev, en, _ = _frame(who)
    q = np.asarray(P, float) - o
    return q @ eu, q @ ev, q @ en


def _load(who, path=None):
    z = dict(np.load(str(path)))
    V = z["v"].astype(float); F = z["f"].astype(np.int64)
    o = _frame(who)[0]
    head = (z["person"] == PID[who]) & (np.linalg.norm(V[F].mean(1) - o, axis=1) < float(os.environ.get("PORT_BALL", 13.0)))   # PORT_BALL: item 3 reaches the neck
    _ORIG.clear(); _ORIG.update({k: z[k] for k in ("person", "protect", "parent") if k in z})
    z["V"] = V; z["f"] = F; z["l"] = z["l"].astype(np.int64); z["cap"] = ~head; z["src"] = np.arange(len(F), dtype=np.int64)
    return z


def _save(path, z, who):
    src = np.asarray(z["src"], np.int64)
    out = dict(v=np.asarray(z["V"], np.float32), f=np.asarray(z["f"], np.int32), l=np.asarray(z["l"], np.uint8))
    for k, a in _ORIG.items():
        out[k] = a[src]
    np.savez(str(path), **out)


hc.frame = _frame; hc.abh = _abh; hc.load = _load; hc.save = _save


def load_in(who):
    z = _load(who, os.environ["PORT_IN"])
    F = z["f"]
    eye = np.load(os.environ[f"PORT_EYE_{who.upper()}"]).astype(bool)
    fr = np.zeros(len(F), bool)
    if who == "groom":
        s = np.load(V8 / "work" / "s4e8.npz"); fm = s["s4frame"].astype(bool)
        from scipy.spatial import cKDTree
        Vs = s["v"].astype(float); Fs = s["f"]; cf = Vs[Fs[fm]].mean(1)
        cen = z["V"][F].mean(1); hd = ~z["cap"]
        d, _ = cKDTree(cf).query(cen[hd]); fr[np.flatnonzero(hd)[d < 1e-4]] = True
    assert len(eye) == len(F)
    return z, {"eye": eye & ~z["cap"], "frame": fr}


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
        if os.environ.get(f"PORT_FACE_N_{who.upper()}") == "1":   # PORT: his brows sit under the frame bar; the paint normal
            n = _frame(who)[3]                                     # leans 30 deg down -> view along the head normal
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
