"""Before/after views of the bride (+ groom for occlusion) around B1: grey | before | after | after with protect tint.
views(dB, dA, out, spots=[(p, half, yaws, elev)])"""
import sys
from pathlib import Path
import numpy as np, cv2
H = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(H))
from look import Look, label

_G = None


def groom():
    global _G
    if _G is None:
        z = np.load(H / "out" / "groom.npz"); _G = (z["v"], z["f"], z["l"])
    return _G


def look_of(d, tint=False):
    gv, gf, gl = groom()
    L = d["l"].astype(np.int16).copy()
    if tint:
        L[d["protect"] & (L == 1)] = 4; L[d["protect"] & (L == 0)] = 3
    V = np.concatenate([d["v"], gv]); F = np.concatenate([d["f"], gf + len(d["v"])]); L = np.concatenate([L, gl])
    return Look(V, F, L)


def views(dB, dA, out, spots, W=300, rows=("grey", "before", "after", "tint")):
    lb = look_of(dB); la = look_of(dA); lt = look_of(dA, True) if "tint" in rows else None
    blocks = []
    for p, half, yaws, elev in spots:
        for r in rows:
            lk, mode = {"grey": (la, "grey"), "before": (lb, "flat"), "after": (la, "flat"), "tint": (lt, "flat")}[r]
            blocks.append(np.concatenate([label(lk.shot(p, half, y, elev, W, mode)[0], f"{r} y{int(y)}{' e%d' % elev if elev else ''}") for y in yaws], 1))
        blocks.append(np.full((5, blocks[-1].shape[1], 3), 255, np.uint8))
    cv2.imwrite(out, np.concatenate(blocks, 0), [cv2.IMWRITE_JPEG_QUALITY, 86])
