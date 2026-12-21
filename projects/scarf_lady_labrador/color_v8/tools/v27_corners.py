"""v27_corners.py IN OUT : eye-corner skin wedges (face_gate K1): in each eye's frontal frame, skin pixels that a 0.15 mm closing of
(white | iris | lash) covers and that touch the white become white; applied to the faces seen there by majority of their pixels."""
import sys
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
E = RD.EmbreeIds(V, F)
for nm in ("R", "L"):
    m = np.load(f"work14/eyemask_{nm}.npz"); ppm = float(m["ppm"]); hw = float(m["hw"])
    ids, fr = RD.ortho(E, None, m["d"], m["c"], hw, hw, ppm); ok = ids >= 0; f = np.clip(ids, 0, None); lab = np.where(ok, L[f], -1)
    eye = (lab == 1) | (lab == 2); win = ndi.binary_dilation(m["op"], iterations=int(0.6 * ppm))
    k = 2 * int(0.15 * ppm) + 1; cl = cv2.morphologyEx(eye.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(bool)
    add = cl & (lab == 0) & win
    nb, cc = cv2.connectedComponents(add.astype(np.uint8)); wd = ndi.binary_dilation(lab == 2, iterations=2); keep = np.zeros_like(add)
    for j in range(1, nb):
        c = cc == j
        if (c & wd).any(): keep |= c
    cnt = np.bincount(ids[keep], minlength=len(F)); tot = np.bincount(ids[ok], minlength=len(F))
    fs = np.flatnonzero((cnt > 0) & (cnt >= 0.5 * tot) & (L == 0))
    A = np.linalg.norm(np.cross(V[F[fs, 1]] - V[F[fs, 0]], V[F[fs, 2]] - V[F[fs, 0]]), axis=1).sum() / 2
    L[fs] = 2; print(nm, "corner wedge skin -> white:", len(fs), "faces", round(float(A), 3), "mm2")
z["l"] = L; np.savez(sys.argv[2], **z)
