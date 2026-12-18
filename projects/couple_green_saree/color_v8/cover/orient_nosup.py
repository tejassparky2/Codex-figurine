"""Orientation for printing the cover pieces WITHOUT supports (owner 2026-12-19: "cant you make it without support?").
Random rotations; among those with >= BED mm2 on the bed, the least area facing down steeper than 45 deg. Writes
A1/SareeCouple-Covers-nosup-in.3mf (gold slot 1, white slot 2)."""
import sys, numpy as np
from scipy.spatial.transform import Rotation as Rot
sys.path.insert(0, "../../../../scripts"); import mesh3mf
BED = 10.0; rots = Rot.random(6000, random_state=2); objs = []
for k, nm in enumerate(("SareeCouple-GoldCuffCover", "SareeCouple-WhiteSleeveCover")):
    m = mesh3mf.read_3mf(f"A1/{nm}-in.3mf").meshes[0]; V = np.asarray(m.vertices, float); F = np.asarray(m.triangles); V -= V.mean(0)
    best = None
    for R in rots:
        W = V @ R.as_matrix().T; W[:, 2] -= W[:, 2].min()
        a, b, c = W[F[:, 0]], W[F[:, 1]], W[F[:, 2]]; n = np.cross(b - a, c - a); ar = np.linalg.norm(n, axis=1) / 2
        nz = n[:, 2] / np.maximum(2 * ar, 1e-12); zc = (a[:, 2] + b[:, 2] + c[:, 2]) / 3
        over = ar[(nz < -0.70) & (zc > 0.3)].sum(); bed = ar[zc < 0.3].sum()
        if bed >= BED and (best is None or over < best[0]): best = (over, bed, W)
    over, bed, W = best; W[:, :2] -= W[:, :2].min(0)
    print(f"{nm}: overhang {over:.1f} mm2, on the bed {bed:.1f} mm2, size {np.ptp(W, 0).round(2)}")
    objs.append((W, F, ["" if k == 0 else mesh3mf.PAINT_CODES[1]] * len(F)))
mesh3mf.write_bambu_project("A1/SareeCouple-Covers-nosup-in.3mf", objs, ["#D9A520", "#F4F4F2"], offsets=[(100, 120), (130, 120)], name="SareeCouple-Covers")
