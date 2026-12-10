"""A17t join (owner a17s: "Please fix join to moon it looks half joined and not right pattern").
Ref (ref_neck_crop_x4): no cup, no lip; above the plain cylinder a STACK OF FLAT DISCS (flare, disc, groove, disc, neck,
collar), and the collar flows into the moon's bottom arc in a smooth CONCAVE fillet: stick and moon read as one casting.
ONE SDF piece, marching cubes:
  stick = revolved profile from the band top up (flat-sided discs, Gaussian-rounded corners sigma ~0.13 mm), core r up into the moon;
  f = smooth union (moon, stick) with a radius that is k_arc along the arc and k_face front/back, and 0 above the band
      centre line (radius blend_r_mid from the moon circle centre) so the crescent outline stays crisp;
  kept part = f, sunk 0.12 mm inside the moon away from the join (no coincident wall: ANIME_METHOD 2b), nothing above
      moon bottom + 3 mm (the orb cradle), MC scraps dropped before Taubin smoothing (A17s lesson).
-> a17t_parts/join.stl (gold) + parts.json. Run after a17t_wand.py."""
import json, numpy as np, trimesh
from skimage.measure import marching_cubes
PR = json.load(open("a17t_prof.json"))
G = json.load(open("a2c_frame.json")); F = json.load(open("a17d_frame.json"))
m, d = np.array(G["m"]), np.array(G["d"]); O = np.array(F["O"]) + d * PR["moon_up"]
EL, UP, NC = (np.array(F[k]) for k in ("e_lat", "up_c", "n_c"))
R_O, R_I, LIFT, DX, C = F["R_O"], F["R_I"], F["LIFT"], F["DX"], F["C"]; MOON_T, BEV = 3.6, 1.25
SH, H = 0.12, 0.06
T0 = PR["ring_t0"]; MB = 66.41 + PR["moon_up"]                          # cylinder top; moon bottom on the axis
# ---- stick profile (r, t)
prof = [(PR["band_base"] - 0.05, PR["band_t1"]), (PR["cyl_r"], PR["band_t1"] + 0.3), (PR["cyl_r"], T0)]
for a, b, r0, r1, kind in PR["discs"]:
    if kind == "flare":                                                    # concave trumpet from the cylinder to the first disc
        prof += [(r0 + (r1 - r0) * (k / 10) ** 2, T0 + a + (b - a) * k / 10) for k in range(1, 11)]
    else:
        prof += [(r0, T0 + a + 0.001), (r1, T0 + b - 0.001)]
top = T0 + PR["discs"][-1][1]
prof += [(PR["core_r"], top + 0.001), (PR["core_r"], MB + 0.3), (0.0, MB + 1.2)]   # core ends just inside the moon bottom (the stick axis leaves the moon slab above: 0.26 mm/mm)
PT0 = np.array([t for r, t in prof]); PR0 = np.array([r for r, t in prof])
PT = np.arange(PR["band_t1"] - 1.5, MB + 6.0, 0.005); PRr = np.interp(PT, PT0, PR0)
n_ = int(4 * PR["seam_sigma"] / 0.005); g_ = np.exp(-0.5 * (np.arange(-n_, n_ + 1) * 0.005 / PR["seam_sigma"]) ** 2); g_ /= g_.sum()
PRr = np.convolve(np.pad(PRr, n_, mode="edge"), g_, "valid")
PRr = np.where(PT < PR["band_t1"], np.minimum(PRr, PR["band_base"] - 0.1), PRr)
ex = EL - d * (EL @ d); ex /= np.linalg.norm(ex); ez = np.cross(ex, d)
def smin(a, b, k):
    k = np.maximum(k, 1e-4); h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def moon_sdf(P):
    q = P - O; x, y, z = q @ EL, q @ UP, q @ NC
    d2 = np.maximum(np.hypot(x, y - LIFT) - R_O, R_I - np.hypot(x - DX, y - C))
    qx, qy = d2 + BEV, np.abs(z) - (MOON_T / 2 - BEV)
    return np.minimum(np.maximum(qx, qy), 0) + np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - BEV
def stick_sdf(P):
    q = P - m; t = q @ d; r = np.linalg.norm(q - np.outer(t, d), axis=1)
    return np.maximum(r - np.interp(t, PT, PRr), (PR["band_t1"] - 0.6) - t), q
lo = np.array([-7.0, PR["band_t1"] - 1.0, -6.5]); hi = np.array([7.0, MB + 3.0, 6.5])
g = [np.arange(lo[i], hi[i] + H, H) for i in range(3)]
A, Bt, Cz = np.meshgrid(*g, indexing="ij"); P = m + np.outer(A.ravel(), ex) + np.outer(Bt.ravel(), d) + np.outer(Cz.ravel(), ez)
mo = moon_sdf(P); st, q = stick_sdf(P)
qq = P - O; rad = np.hypot(qq @ EL, qq @ UP - LIFT)                       # distance from the moon circle centre (in-plane)
lat, dep = np.abs(q @ ex), np.abs(q @ ez)
wa = lat ** 2 / np.maximum(lat ** 2 + dep ** 2, 1e-9)                     # 1 along the arc, 0 front/back
k = (PR["k_face"] + (PR["k_arc"] - PR["k_face"]) * wa) * np.clip((rad - PR["blend_r_mid"]) / 1.0, 0, 1)
f = smin(mo, st, k)
h = (f + SH * np.clip(1 - (mo - f) / 0.15, 0, 1)).reshape(A.shape)
h = np.maximum(h, Bt - (MB + 2.5))
h[0], h[-1], h[:, 0], h[:, -1], h[:, :, 0], h[:, :, -1] = 1, 1, 1, 1, 1, 1
V, Fc, _, _ = marching_cubes(h, 0.0, spacing=(H, H, H))
V = V + lo; W = m + np.outer(V[:, 0], ex) + np.outer(V[:, 1], d) + np.outer(V[:, 2], ez)
tm = trimesh.Trimesh(W, Fc, process=True); tm = max(tm.split(only_watertight=False), key=lambda b: len(b.faces))
trimesh.smoothing.filter_taubin(tm, iterations=6)
if tm.volume < 0: tm.invert()
tt = (tm.vertices - m) @ d
print("join: faces %d, watertight %s, vol %.1f, t %.2f..%.2f (moon bottom %.2f, cylinder top %.2f)" % (len(tm.faces), tm.is_watertight, tm.volume, tt.min(), tt.max(), MB, T0))
tm.export("a17t_parts/join.stl"); PJ = json.load(open("a17t_parts/parts.json")); PJ["join"] = "gold"; json.dump(PJ, open("a17t_parts/parts.json", "w"), indent=1)
