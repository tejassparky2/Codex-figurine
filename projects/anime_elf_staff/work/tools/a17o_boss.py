"""A17o boss (owner circle a17n: the ref's crescent bottom thickens into a broad rounded gold boss the neck grows out of).
SDF smooth union of the analytic lens moon, an ellipsoid boss (8.4 wide, 5.6 deep, 4.8 tall along the staff axis) and the
neck top cylinder; the part is the blended solid, sunk 0.12 mm inside the moon away from the boss (so no wall is coincident
with the moon: rule 2b), meshed by marching cubes -> a17o_parts/boss.stl (gold), added to parts.json. Run after a17o_wand.py."""
import json, numpy as np
from skimage.measure import marching_cubes
G = json.load(open("a2c_frame.json")); F = json.load(open("a17d_frame.json"))
m, d = np.array(G["m"]), np.array(G["d"]); O = np.array(F["O"]) + d * 1.9
EL, UP, NC = (np.array(F[k]) for k in ("e_lat", "up_c", "n_c"))
R_O, R_I, LIFT, DX, C = F["R_O"], F["R_I"], F["LIFT"], F["DX"], F["C"]; MOON_T, BEV = 3.6, 1.25
BC_T, BA, BH, BD = 67.6, 4.2, 2.4, 2.8         # boss centre on the axis (t), semi-axes: lateral, along the axis, depth
CY_R, CY_T0, CY_T1 = 2.45, 64.9, 67.6          # neck top cylinder flowing into the boss
K1, K2, SH, H = 1.6, 1.0, 0.12, 0.07           # blend radii (moon-boss, boss-cylinder), sink depth away from the boss, grid step
ex = EL - d * (EL @ d); ex /= np.linalg.norm(ex); ez = np.cross(ex, d)
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def moon_sdf(P):
    q = P - O; x, y, z = q @ EL, q @ UP, q @ NC
    d2 = np.maximum(np.hypot(x, y - LIFT) - R_O, R_I - np.hypot(x - DX, y - C))
    qx, qy = d2 + BEV, np.abs(z) - (MOON_T / 2 - BEV)
    return np.minimum(np.maximum(qx, qy), 0) + np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - BEV
def boss_sdf(P):
    q = P - (m + d * BC_T); u = np.stack([q @ ex / BA, q @ d / BH, q @ ez / BD], -1); k0 = np.linalg.norm(u, axis=-1)
    k1 = np.linalg.norm(u / np.array([BA, BH, BD]), axis=-1); e = k0 * (k0 - 1) / np.maximum(k1, 1e-9)   # ellipsoid sdf approx (IQ)
    q2 = P - m; t = q2 @ d; r = np.linalg.norm(q2 - np.outer(t, d), axis=1)
    cy = np.maximum(r - CY_R, np.maximum(CY_T0 - t, t - CY_T1))
    return smin(e, cy, K2)
lo = np.array([-8.0, 61.5, -6.0]); hi = np.array([8.0, 72.0, 6.0])        # box in (ex, t, ez)
g = [np.arange(lo[i], hi[i] + H, H) for i in range(3)]
A, Bt, Cz = np.meshgrid(*g, indexing="ij"); P = (m + np.outer(A.ravel(), ex) + np.outer(Bt.ravel(), d) + np.outer(Cz.ravel(), ez))
mo = moon_sdf(P); f = smin(mo, boss_sdf(P), K1)
h = (f + SH * np.clip(1 - (mo - f) / 0.15, 0, 1)).reshape(A.shape)   # far from the boss the part sinks SH inside the moon (no coincident wall, no lip gap: the first try, keep only mo - f > EPS, left a 0.004 mm wedge gap at the lip)
h[0], h[-1], h[:, 0], h[:, -1], h[:, :, 0], h[:, :, -1] = 1, 1, 1, 1, 1, 1
V, Fc, _, _ = marching_cubes(h, 0.0, spacing=(H, H, H))
V = V + lo; W = m + np.outer(V[:, 0], ex) + np.outer(V[:, 1], d) + np.outer(V[:, 2], ez)
import trimesh
tm = trimesh.Trimesh(W, Fc, process=True); trimesh.smoothing.filter_taubin(tm, iterations=6)
if tm.volume < 0: tm.invert()
print("boss: faces %d, watertight %s, vol %.1f, bodies %d, min t %.2f" % (len(tm.faces), tm.is_watertight, tm.volume, len(tm.split(only_watertight=False)), ((tm.vertices - m) @ d).min()))
mv = np.array(trimesh.load("a17o_parts/moon.stl").vertices); print("analytic moon sdf on moon mesh verts near boss: max |sdf| %.3f" % np.abs(moon_sdf(mv[np.abs((mv - m) @ d - 68) < 4])).max())
tm.export("a17o_parts/boss.stl"); P_ = json.load(open("a17o_parts/parts.json")); P_["boss"] = "gold"; json.dump(P_, open("a17o_parts/parts.json", "w"), indent=1)
