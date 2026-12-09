"""r1h shared helpers: inputs (groom r1e final, bride r1g final), working-frame load/save (r1d), face frames, the masks
that never change (groom glasses frame, both people's designed eyes), and the couple_gown_sherwani r6 brow tools
(hmap.Proj height maps, relief.paint_h, s_brows2 trace) imported ahead of this job's own color_r1/face/hmap.py.
Labels 0 skin 1 black 2 white 3 gold 4 green 5 red."""
import sys, os, json
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
JOBD = H.parent
ROOT = H.parents[2]
sys.path.insert(0, str(JOBD / "color_r1e"))
import r1e, r1d, rv, ffcam  # noqa: E402  (r1d puts ROOT, scripts, color_r1, color_r1/face on the path)
R6 = ROOT / "projects" / "couple_gown_sherwani" / "color_r6"
sys.path.insert(0, str(R6))
for _m in ("hmap",):              # this job's color_r1/face/hmap.py must not shadow r6/hmap.py
    sys.modules.pop(_m, None)
import r6, hmap, relief  # noqa: E402
assert hasattr(hmap, "Proj"), hmap.__file__

SKIN, BLACK, WHITE, GOLD, GREEN, RED = range(6)
APRICOT = "#E6BAA8"               # customer's skin choice 2026-12-09 (as printed)
HEX_APRICOT = [APRICOT] + list(rv.HEXPV[1:])
IN = {"groom": JOBD / "color_r1e" / "work" / "final" / "groom.npz",
      "bride": JOBD / "color_r1g" / "work" / "final" / "bride.npz"}
WORK = H / "work"
ART = JOBD / "approved" / "couple_green_saree_v2.png"


def load(who, path=None):
    return r1e.load(str(path or IN[who]), who)


def save(path, z, who):
    r1e.save(str(path), z, who)


def frame(who):
    return r1e.frame(who)


def abh(who, P):
    o, eu, ev, en, _ = frame(who)
    q = np.asarray(P, float) - o
    return q @ eu, q @ ev, q @ en


def masks(who, z=None):
    """dict(frame=bool per face (groom glasses, else zeros), eye=bool per face (designed eye protect)).
    Transferred point-in-triangle from the round that made them; cached in work/<who>_masks.npz."""
    z = load(who) if z is None else z
    cache = WORK / f"{who}_masks.npz"
    F = z["f"]
    if cache.exists():
        m = np.load(cache)
        if len(m["eye"]) == len(F):
            return {k: m[k] for k in m.files}
    V = z["V"]; C = V[F].mean(1); a, b, h = abh(who, C)
    head = (np.abs(a) < 14) & (b > -8) & (b < 8) & (h > -12)
    out = {}
    if who == "groom":
        S = r1e.load(str(JOBD / "color_r1e/work/groom_e3c.npz"), "groom")
        fr = np.load(JOBD / "color_r1e/work/groom_e3c_frame.npy")
        out["frame"] = r1e.transfer(S["V"], S["f"], fr, V, F, sel=head)
        S2 = r1e.load(str(JOBD / "color_r1e/work/groom_e4.npz"), "groom")
        pr = np.load(JOBD / "color_r1e/work/groom_e4_prot.npy")
        out["eye"] = r1e.transfer(S2["V"], S2["f"], pr, V, F, sel=head)
    else:
        S = r1e.load(str(JOBD / "color_r1g/work/bride_g3h.npz"), "bride")
        pr = np.load(JOBD / "color_r1g/work/bride_g2h_prot.npy")
        sa, sb, sh = abh("bride", S["V"][S["f"]].mean(1))
        pr_eye = pr & (sb < 1.0)            # the r1g protect holds eyes AND brows: eyes lie below b 1.0 (brows above 1.4)
        out["eye"] = r1e.transfer(S["V"], S["f"], pr_eye, V, F, sel=head)
        out["frame"] = np.zeros(len(F), bool)
    np.savez(cache, **out)
    return out


def look(z, hexes=None, hide=None):
    F = z["f"]; L = z["l"]
    if hide is not None:
        F = F[~hide]; L = L[~hide]
    return rv.Look(z["V"], F, L, hexes or HEX_APRICOT)
