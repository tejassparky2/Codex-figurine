"""r1k shared: inputs = the r1j READY finals (color_r1j/ready/final/{groom,bride}.npz, keys v f l cap), LABELS ONLY
(owner rule: colour fixes patch the READY file in place; same v, f, cap).  Face frame = color_r1/work/frames.json
(ffcam), working-frame load via r1e/r1d.  Masks (eye designs, glasses frame, protect) transferred point-in-triangle
from color_r1j/work/<who>_j2_*.npy (same part frame, the finals are j2 after micro-edge collapse).
Labels 0 skin 1 black 2 white 3 gold 4 green 5 red."""
import sys
from pathlib import Path
import numpy as np
K = Path(__file__).resolve().parent
JOBD = K.parent
sys.path.insert(0, str(JOBD / "color_r1h"))
import h_common as hc  # noqa: E402
from h_common import r1e, rv, ffcam  # noqa: E402
WORK = K / "work"; REN = K / "renders"
WORK.mkdir(exist_ok=True); REN.mkdir(exist_ok=True)
FINAL = JOBD / "color_r1j" / "ready" / "final"
J2 = JOBD / "color_r1j" / "work"
SKIN, BLACK, WHITE, GOLD, GREEN, RED = range(6)


def load_final(who):
    return hc.load(who, FINAL / f"{who}.npz")


def fabh(who, z):
    C = z["V"][z["f"]].mean(1)
    return hc.abh(who, C)


def masks(who, z):
    cache = WORK / f"{who}_masks_final.npz"
    if cache.exists():
        m = np.load(cache)
        if len(m["eye"]) == len(z["f"]):
            return {k: m[k] for k in m.files}
    S = hc.load(who, J2 / f"{who}_j2.npz")
    a, b, h = fabh(who, z)
    head = (np.abs(a) < 16) & (b > -10) & (b < 10) & (h > -14)
    out = {}
    for k in ("eye", "frame", "protect"):
        src = np.load(J2 / f"{who}_j2_{k}.npy")
        out[k] = r1e.transfer(S["V"], S["f"], src, z["V"], z["f"], sel=head)
    np.savez(cache, **out)
    return out


def edge_len(V, F):
    e = np.stack([np.linalg.norm(V[F[:, 1]] - V[F[:, 0]], axis=1), np.linalg.norm(V[F[:, 2]] - V[F[:, 1]], axis=1),
                  np.linalg.norm(V[F[:, 0]] - V[F[:, 2]], axis=1)], 1)
    return e
