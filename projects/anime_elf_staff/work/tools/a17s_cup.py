"""A17r cup (owner a17o "See how stick is joined to moon"; coordinator: the cup wall must not be a cut sheet with a peak).
ONE smooth SDF piece, meshed by marching cubes: the turned profile from the cylinder top up (ring, bead, groove, convex bell,
cup r cup_r) as a revolved field, smoothly INTERSECTED (radius lip_round) with the zone under the moon's outer arc + lip_wrap,
so the cup lip is rounded and rises evenly lip_wrap up the moon's front and back faces; then smooth-unioned with the moon
(0.5 mm fillet) and sunk 0.12 mm inside the moon away from the cup (no coincident walls: rule 2b, as the a17o boss).
-> a17s_parts/cup.stl (gold) + parts.json. Run after a17s_wand.py."""
import json, math, numpy as np
from skimage.measure import marching_cubes
PR = json.load(open("a17s_prof.json"))
G = json.load(open("a2c_frame.json")); F = json.load(open("a17d_frame.json"))
m, d = np.array(G["m"]), np.array(G["d"]); O = np.array(F["O"]) + d * PR["moon_up"]
EL, UP, NC = (np.array(F[k]) for k in ("e_lat", "up_c", "n_c"))
R_O, R_I, LIFT, DX, C = F["R_O"], F["R_I"], F["LIFT"], F["DX"], F["C"]; MOON_T, BEV = 3.6, 1.25
K_LIP, K_MOON, SH, H = PR["lip_round"], 0.5, 0.12, 0.06
def arcband(t0, t1, r_in, r_out, n=24): return [(r_in + (r_out - r_in) * math.sin(math.pi * k / n), t0 + (t1 - t0) * k / n) for k in range(n + 1)]
P = PR
prof = ([(P["band_base"] - 0.05, P["band_t1"]), (P["cyl_r"], P["band_t1"] + 0.3)] + arcband(P["ring_t0"], P["ring_t1"], P["cyl_r"], P["ring_r"]) + arcband(P["ring_t1"], P["bead_t1"], P["cyl_r"], P["bead_r"])[1:]
        + [(P["groove_r"], P["bead_t1"] + 0.3), (P["groove_r"], P["groove_t1"])]
        + [(P["groove_r"] + (P["cup_r"] - P["groove_r"]) * math.sin(math.pi / 2 * k / 20), P["groove_t1"] + (P["cup_t1"] - 0.5 - P["groove_t1"]) * k / 20) for k in range(1, 21)]
        + [(P["cup_r"], 90.0)])
PT0 = np.array([t for r, t in prof]); PR0 = np.array([r for r, t in prof])
PT = np.arange(P["band_t1"] - 1.5, P["cup_t1"] + 6.0, 0.01); PRr = np.interp(PT, PT0, PR0, left=P["cyl_r"])
_g = np.exp(-0.5 * (np.arange(-120, 121) * 0.01 / P["seam_sigma"]) ** 2); _g /= _g.sum()
PRr = np.convolve(np.pad(PRr, 120, mode="edge"), _g, "valid")          # A17s: smooth profile = ~0.4 mm fillets, no kink at the cylinder
PRr = np.where(PT < P["band_t1"], np.minimum(PRr, P["band_base"] - 0.1), PRr)   # inside the lathe band
ex = EL - d * (EL @ d); ex /= np.linalg.norm(ex); ez = np.cross(ex, d)
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def moon_sdf(P):
    q = P - O; x, y, z = q @ EL, q @ UP, q @ NC
    d2 = np.maximum(np.hypot(x, y - LIFT) - R_O, R_I - np.hypot(x - DX, y - C))
    qx, qy = d2 + BEV, np.abs(z) - (MOON_T / 2 - BEV)
    return np.minimum(np.maximum(qx, qy), 0) + np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - BEV
def cup_sdf(P):
    q2 = P - m; t = q2 @ d; r = np.linalg.norm(q2 - np.outer(t, d), axis=1)
    rev = np.maximum(r - np.interp(t, PT, PRr), (P_["band_t1"] - 0.6) - t)    # revolved profile; bottom 0.6 inside the lathe band
    return smax(rev, t - P_["t_cap"], K_LIP)                                   # A17s: LEVEL rim (plane cap), rounded lip
def smax(a, b, k): return -smin(-a, -b, k)
P_ = PR
lo = np.array([-6.5, PR["band_t1"] - 1.0, -6.5]); hi = np.array([6.5, PR["t_cap"] + 2.0, 6.5])        # box in (ex, t, ez)
g = [np.arange(lo[i], hi[i] + H, H) for i in range(3)]
A, Bt, Cz = np.meshgrid(*g, indexing="ij"); P = (m + np.outer(A.ravel(), ex) + np.outer(Bt.ravel(), d) + np.outer(Cz.ravel(), ez))
mo = moon_sdf(P); f = smin(mo, cup_sdf(P), K_MOON)
h = (f + SH * np.clip(1 - (mo - f) / 0.15, 0, 1)).reshape(A.shape)   # far from the boss the part sinks SH inside the moon (no coincident wall, no lip gap: the first try, keep only mo - f > EPS, left a 0.004 mm wedge gap at the lip)
h = np.maximum(h, Bt - (PR['t_cap'] + 1.2))   # A17s: nothing above the rim + 1.2 (the sunk moon copy near the orb cradle made a stray gold sliver)
h[0], h[-1], h[:, 0], h[:, -1], h[:, :, 0], h[:, :, -1] = 1, 1, 1, 1, 1, 1
V, Fc, _, _ = marching_cubes(h, 0.0, spacing=(H, H, H))
V = V + lo; W = m + np.outer(V[:, 0], ex) + np.outer(V[:, 1], d) + np.outer(V[:, 2], ez)
import trimesh
tm = trimesh.Trimesh(W, Fc, process=True); tm = max(tm.split(only_watertight=False), key=lambda b: len(b.faces))   # A17s: drop MC scraps first (Taubin flung a 2-face scrap 4 mm)
trimesh.smoothing.filter_taubin(tm, iterations=6)
if tm.volume < 0: tm.invert()
print("cup t max %.2f" % ((tm.vertices - m) @ d).max()); print("cup: faces %d, watertight %s, vol %.1f, bodies %d, min t %.2f" % (len(tm.faces), tm.is_watertight, tm.volume, len(tm.split(only_watertight=False)), ((tm.vertices - m) @ d).min()))
mv = np.array(trimesh.load("a17s_parts/moon.stl").vertices); print("analytic moon sdf on moon mesh verts near boss: max |sdf| %.3f" % np.abs(moon_sdf(mv[np.abs((mv - m) @ d - PR['cup_t1']) < 4])).max())
tm.export("a17s_parts/cup.stl"); PJ = json.load(open("a17s_parts/parts.json")); PJ["cup"] = "gold"; json.dump(PJ, open("a17s_parts/parts.json", "w"), indent=1)
