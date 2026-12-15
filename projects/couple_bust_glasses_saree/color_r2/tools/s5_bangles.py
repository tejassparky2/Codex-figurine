"""Bangle ends that stayed skin (r1 bump_gate clay part 12 holds wrist + bangles, so the part rule could not reach them).
Geometry rule: the stack is a set of rings round her wrist.  Axis = least-variance direction of the gold + purple bangle
faces (rings: short along the axis, wide across); inside the stack's axial extent a face further than R_CUT from the
axis is bangle (proud of the wrist), so skin there takes the nearest bangle label (gold or purple).
usage: s5_bangles.py IN.npz OUT.npz   (the WHOLE in bust_r1 face order with 'person', or parts/bride.npz; env CUT_FRAC 0.6, T_PCT 1)"""
import sys; sys.path.insert(0, "scripts")
import numpy as np, meshops
from scipy.spatial import cKDTree
z = dict(np.load(sys.argv[1])); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].copy()
c = V[F].mean(1); _, area = meshops.face_normals_areas(V, F)
B = (z["person"] == 1) if "person" in z else np.ones(len(F), bool)
box = B & (c[:, 0] > -24) & (c[:, 0] < 4) & (c[:, 1] > -32) & (c[:, 1] < -8) & (c[:, 2] > 12) & (c[:, 2] < 34)
PARTS = (12, 14, 15, 16, 17, 27)   # r1 bump_gate clay parts of the bangle stack (same face order as bust_r1 / c4)
part = np.load("projects/couple_bust_glasses_saree/color_r1/work/clay_parts.npz")["part"]
import os
if "person" not in z:   # a part (no whole face order): clay part id of the coincident whole face (bust_r1)
    w = np.load("projects/couple_bust_glasses_saree/color_r1/work/bust_r1.npz"); cw = w["v"][w["f"]].mean(1)
    bx = (cw[:, 0] > -26) & (cw[:, 0] < 6) & (cw[:, 1] > -34) & (cw[:, 1] < -6) & (cw[:, 2] > 10) & (cw[:, 2] < 36)
    ib = np.flatnonzero(bx); d, j = cKDTree(cw[ib]).query(c); part = np.where(d < 0.05, part[ib[j]], -1)
    L[(L == 4) & z.get("brush_gold", np.zeros(len(F), bool))] = 6
bang = box & np.isin(L, [4, 6]) & np.isin(part, PARTS)
o = c[bang].mean(0); w, U = np.linalg.eigh(np.cov((c[bang] - o).T)); ax = U[:, 0]
t = (c - o) @ ax; r = np.linalg.norm((c - o) - np.outer(t, ax), axis=1)
FRAC = float(os.environ.get('CUT_FRAC', 0.6)); PCT = float(os.environ.get('T_PCT', 1))
tlo, thi = np.percentile(t[bang], [PCT, 100 - PCT]); rb = np.median(r[bang])
near_wrist = box & (L == 0) & (((t > thi + 0.5) & (t < thi + 3)) | ((t < tlo - 0.5) & (t > tlo - 3)))
rw = np.median(r[near_wrist]) if near_wrist.any() else rb - 1.0
R_CUT = rw + FRAC * (rb - rw)
bad = box & (L == 0) & (t > tlo) & (t < thi) & (r > R_CUT)
ok = np.flatnonzero(bang); _, j = cKDTree(c[ok]).query(c[bad]); L[bad] = L[ok[j]]
print(f"axis {ax.round(3)} stack t {tlo:.1f}..{thi:.1f} mm, r bangle {rb:.2f} wrist {rw:.2f} cut {R_CUT:.2f}; skin -> bangle {area[bad].sum():.1f} mm2 "
      f"(gold {area[bad & (L == 6)].sum():.1f}, purple {area[bad & (L == 4)].sum():.1f})")
if "person" not in z: z["brush_gold"] = L == 6; L[L == 6] = 4
z["l"] = L; np.savez(sys.argv[2], **z)
