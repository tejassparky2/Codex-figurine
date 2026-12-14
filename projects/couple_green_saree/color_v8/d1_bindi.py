"""color_v8 d1 (stage 2, row 1d): the bindi as a TRUE circle.  s3 cut the disc (d 0.70 mm) on the existing triangles, so
its edge is a polygon with one vertex per crossed edge (view_sawtooth flags red|skin spots round it).  Here the annulus
|r - d/2| < BAND mm is first cut along K radial lines through the centre (face_trace.cut_split on the signed distance to
each line, NaN outside the band) so that the circle crosses at least 2K edges, then cut again on the exact circle
r = d/2 (in her head frame, centre from work/design.json), and the faces of the band are relabelled by their centroid:
inside -> red, outside -> skin (only faces that are red or skin now; nothing else changes).  max chord error with K
lines: (d/2)(1 - cos(90/K deg)).  usage: d1_bindi.py in.npz out.npz"""
import sys, json
from pathlib import Path
H0 = Path(__file__).resolve().parent
sys.path.insert(0, str(H0)); sys.path.insert(0, str(H0.parents[2] / "scripts"))
import numpy as np, v8, meshops
from face_trace import cut_split

K, BAND = 24, 0.25     # r2: band 0.07 left the big triangles uncut (their corners were NaN) -> a wedge
z = dict(np.load(sys.argv[1])); OUT = sys.argv[2]
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool); par = z["parent"].astype(np.int64)
fr = json.load(open(H0 / "work/frames.json"))["bride"]
o, R, U, N = (np.asarray(fr[k], float) for k in ("origin", "right", "up", "normal"))
info = json.load(open(H0 / "work/design.json"))["bindi"]
uc, vc = info["centre_uv"]; rad = info["d"] / 2


def uvn(P):
    q = P - o; return q @ R, q @ U, q @ N


_, ar0 = meshops.face_normals_areas(V, F)
c0 = V[F].mean(1); u0, v0, n0 = uvn(c0)
red0 = float(ar0[(L == v8.RED) & (np.hypot(u0 - uc, v0 - vc) < rad + 0.3) & (per == 1)].sum())
ncut_tot = 0
for k in range(K):
    th = np.pi * k / K
    u, v, n = uvn(V)
    r = np.hypot(u - uc, v - vc)
    okv = (np.abs(r - rad) < BAND) & (n > -2.0)
    s = np.where(okv, (u - uc) * np.sin(th) - (v - vc) * np.cos(th), np.nan)
    V, F, (L, par, prot, per), nc = cut_split(V, F, s, [L, par, prot, per]); ncut_tot += nc
u, v, n = uvn(V)
s = np.where((np.hypot(u - uc, v - vc) < rad + 0.6) & (n > -2.0), np.hypot(u - uc, v - vc) - rad, np.nan)
# r3: tmin 0.02 (default 0.06 snapped crossings on the long lower-left edges by ~0.03 mm = visible teeth)
V, F, (L, par, prot, per), nc = cut_split(V, F, s, [L, par, prot, per], tmin=0.02); ncut_tot += nc
s = np.concatenate([s, np.zeros(len(V) - len(s))])
c = V[F].mean(1); u, v, n = uvn(c)
rc = np.hypot(u - uc, v - vc)
# every face with all corners in the field lies wholly on one side of the circle now: its centroid side is exact
zone = (per == 1) & (n > -2.0) & np.isfinite(s[F]).all(1) & np.isin(L, [v8.RED, v8.SKIN])
L[zone & (rc < rad)] = v8.RED; L[zone & (rc >= rad)] = v8.SKIN
prot[zone & (rc < rad)] = True
_, ar = meshops.face_normals_areas(V, F)
red1 = float(ar[(L == v8.RED) & (rc < rad + 0.3) & (per == 1)].sum())
# boundary vertex count round the circle (edges between red and skin faces in the zone)
fa, fb, ev = meshops.face_adjacency(F, len(V))
be = ((L[fa] == v8.RED) != (L[fb] == v8.RED)) & zone[fa] & zone[fb]
nb = int(be.sum())
rep = {"K_lines": K, "band_mm": BAND, "faces_cut": int(ncut_tot), "red_before_mm2": round(red0, 4), "red_after_mm2": round(red1, 4),
       "disc_mm2": round(float(np.pi * rad * rad), 4), "boundary_edges": nb,
       "max_chord_err_mm": round(float(rad * (1 - np.cos(np.pi / (2 * K)))), 5), "faces": int(len(F))}
print(rep)
z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(z["l"].dtype), person=per.astype(np.int8), protect=prot, parent=par)
np.savez(OUT, **z)
json.dump(rep, open(H0 / "work/d1.json", "w"), indent=1)
