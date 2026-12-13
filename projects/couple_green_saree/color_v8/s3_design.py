"""color_r1 stage 3: designed flat features on her head, cut conformingly into the mesh (face_trace.cut_split: zero level
of a per-vertex field, watertight, no slivers) and painted red, then marked protect.
  - BINDI: disc, diameter BINDI_D, on her face midline (nose ridge) at BINDI_V*D above the eye midpoint.  Measured on
    input/customer_render.png: pupils 29.5 px apart, red core ~2.75 px across -> 0.685 mm at her D 7.35 mm; centre
    8.4 px = 0.285 D above the pupils' midpoint.
  - SINDOOR: the photo has a clear red streak in the parting (6 x 7 px = ~1.5 x 1.7 mm, core ~3 px = 0.75 mm wide)
    starting at the hairline -> stadium SIN_W wide from SIN_DOWN below her hairline (on the midline) to SIN_UP above.
in: work/ft.npz (face_trace output) ; out: work/design.npz (v, f, l, parent, protect, person) + work/design.json
usage: s3_design.py in.npz out.npz"""
import sys, json
sys.path.insert(0, "projects/couple_green_saree/color_v8"); sys.path.insert(0, "scripts")
import numpy as np, v8 as job
from face_trace import cut_split

BINDI_D, BINDI_V = 0.70, 0.285
SIN_W, SIN_DOWN, SIN_UP = 0.75, 0.15, 1.7

z = np.load(sys.argv[1])
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
par = z["parent"].astype(np.int64); prot = z["protect"].astype(bool); per = z["person"].astype(np.int8)
fr = json.load(open("projects/couple_green_saree/color_v8/work/frames.json"))["bride"]
o, R, U, N = (np.asarray(fr[k], float) for k in ("origin", "right", "up", "normal")); D = fr["interocular_mm"]
rel = V - o; u, v, n = rel @ R, rel @ U, rel @ N
c = V[F].mean(1); cu, cv, cn = (c - o) @ R, (c - o) @ U, (c - o) @ N
her = per == 1
# face midline from the nose ridge: most forward point per height band, v in [-2.5, -0.8] mm
band = her & (np.abs(cu) < 2.0) & (cv > -2.5) & (cv < -0.8)
k = np.argsort(-cn[band])[:40]
umid = float(np.median(cu[band][k]))
print(f"bride midline u = {umid:+.3f} mm (nose ridge)")
info = {"midline_u": umid}

# --- bindi
v0 = BINDI_V * D
front = (n > -2.0) & (np.abs(u - umid) < 3) & (np.abs(v - v0) < 3)
s = np.where(front, np.hypot(u - umid, v - v0) - BINDI_D / 2, np.nan)
V, F, (L, par, prot, per), ncut = cut_split(V, F, s, [L, par, prot, per])
s = np.concatenate([s, np.full(len(V) - len(s), np.nan)])
rel = V - o; u, v, n = rel @ R, rel @ U, rel @ N
sf = np.hypot(V[F][:, :, :] @ R - o @ R - umid, V[F] @ U - o @ U - v0).mean(1) - BINDI_D / 2
fn = (V[F].mean(1) - o) @ N
m = (sf < 0) & (fn > -2.0) & (per == 1)
L[m] = job.RED; prot[m] = True
area = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
print(f"bindi: d {BINDI_D} mm at v {v0:.2f} mm, {ncut} faces cut, {m.sum()} faces red, {area[m].sum():.3f} mm2 "
      f"(disc {np.pi * BINDI_D ** 2 / 4:.3f})")
info["bindi"] = {"centre_uv": [umid, v0], "d": BINDI_D, "area_mm2": float(area[m].sum()),
                 "centre_xyz": (o + R * umid + U * v0).tolist()}

# --- sindoor: hairline on the midline = lowest black face (her, front-facing, above the brows)
c = V[F].mean(1); cu, cv, cn = (c - o) @ R, (c - o) @ U, (c - o) @ N
hl = (per == 1) & (L == job.BLACK) & (np.abs(cu - umid) < 0.4) & (cv > 0.6 * D) & (cv < 2.5 * D) & (cn > -6)
v_hl = float(cv[hl].min())
va, vb = v_hl - SIN_DOWN, v_hl + SIN_UP
print(f"hairline on the midline at v {v_hl:.2f} mm ({v_hl / D:.2f} D)")
up_side = (np.abs(u - umid) < 2) & (v > v_hl - 2) & (v < v_hl + 4) & (n > -8)
d_seg = np.hypot(u - umid, np.clip(v, va, vb) - v)
s = np.where(up_side, d_seg - SIN_W / 2, np.nan)
V, F, (L, par, prot, per), ncut = cut_split(V, F, s, [L, par, prot, per])
c = V[F].mean(1); cu, cv, cn = (c - o) @ R, (c - o) @ U, (c - o) @ N
q = V[F]; qu = (q - o) @ R; qv = (q - o) @ U
sf = np.hypot(qu - umid, np.clip(qv, va, vb) - qv).mean(1) - SIN_W / 2
m = (sf < 0) & (per == 1) & (np.abs(cu - umid) < 2) & (cv > v_hl - 2) & (cv < v_hl + 4) & (cn > -8) \
    & np.isin(L, [job.BLACK, job.SKIN])
L[m] = job.RED; prot[m] = True
area = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
print(f"sindoor: {SIN_W} mm wide, v {va:.2f}..{vb:.2f} mm, {ncut} faces cut, {m.sum()} faces red, {area[m].sum():.3f} mm2")
info["sindoor"] = {"w": SIN_W, "v": [va, vb], "hairline_v": v_hl, "area_mm2": float(area[m].sum())}
np.savez(sys.argv[2], v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), parent=par.astype(np.int32),
         protect=prot, person=per)
json.dump(info, open("projects/couple_green_saree/color_v8/work/design.json", "w"), indent=1)
