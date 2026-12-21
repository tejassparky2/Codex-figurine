"""c6_rimgaps.py IN OUT: close the short gaps ALONG the glasses frame where it is fused to the face (owner r1c: "Trace correctly").
Views yaw 0 / -30 / +30 at 100 px/mm over the glasses: frame pixels = grey faces below the hair band; closed with a 0.25 mm disk;
faces whose pixels fall in the added gap (>= 60 % of their pixels, in at least one view) and are skin/black and not protected -> grey.
(Geometry growth by curvature / height failed: wrinkles under the rims went grey, r1d.)"""
import sys
from pathlib import Path
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
PPM = 100; CLOSE = 0.25; GREY = 3
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); pr = z["protect"].astype(bool)
C = V[F].mean(1); E = RD.EmbreeIds(V, F)
k = 2 * int(CLOSE * PPM) + 1; disk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
hit = np.zeros(len(F)); tot = np.zeros(len(F))
for yaw in (0, -30, 30):
    ids, fr = RD.ortho(E, None, RD.view_dir(yaw, 0), np.array([0, -20, 119.5]), 19, 7.5, PPM)
    ok = ids >= 0; f = np.clip(ids, 0, None)
    frame = ok & (L[f] == GREY) & (C[f][..., 2] < 126.0)
    closed = cv2.morphologyEx(frame.astype(np.uint8), cv2.MORPH_CLOSE, disk).astype(bool)
    gap = closed & ~frame & ok
    np.add.at(tot, f[ok], 1); np.add.at(hit, f[gap], 1)
frac = np.where(tot > 0, hit / np.maximum(tot, 1), 0)
m = (frac >= 0.6) & np.isin(L, [0, 1]) & ~pr
L[m] = GREY
A = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
print("rim gaps -> grey:", int(m.sum()), "faces,", round(float(A[m].sum()), 2), "mm2")
z["l"] = L.astype(np.int16); np.savez(sys.argv[2], **z)
