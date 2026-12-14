"""color_v8 s4d: smooth the hair|skin (black|skin) contour of one person in a halo round the boundary, by the proven
smooth_binary_contour (r1i_lib: vertex Laplacian of the +-1 label field, then an exact conforming zero-contour split).
Never touches: his frame faces and a FRB mm band round them, protected faces (lashes / brows / eyes), other labels.
Regions (head frame u/v/n of v8.frame(who)):
  nape    : boundary faces n < -15.5 (~20 mm behind the face front), v < -3
  temples : |u| > 6, -4.5 < v < 6, n > -13 (temple / sideburn, in front of the ear)
usage: s4d_smooth.py in.npz out.npz who region [passes] [halo_mm]   (defaults 6 passes, 1.35 mm halo)"""
import sys, os, json
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / "color_r1i"))
import numpy as np, v8
from scipy.spatial import cKDTree
import r1i_lib as RL

src, out, who, region = sys.argv[1:5]
passes = int(sys.argv[5]) if len(sys.argv) > 5 else 6
halo = float(sys.argv[6]) if len(sys.argv) > 6 else 1.35
FRB = float(os.environ.get("S4D_FRB", "0.3"))
z = dict(np.load(src)); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
GL = z["s4frame"].astype(bool) if "s4frame" in z else np.zeros(len(F), bool)
pid = 0 if who == "groom" else 1
o, R, U, N, _ = v8.frame(who)
c = V[F].mean(1); q = c - o; u, v, n = q @ R, q @ U, q @ N
me = per == pid
E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(F)), 3)
key = E[:, 0] * len(V) + E[:, 1]; o_ = np.argsort(key); k = key[o_]; same = k[1:] == k[:-1]
a = fid[o_][:-1][same]; b = fid[o_][1:][same]
hb = (L == v8.BLACK) & ~prot & ~GL & me; sk = (L == v8.SKIN) & me
bd = np.zeros(len(F), bool); m = hb[a] & sk[b]; bd[a[m]] = True; m = hb[b] & sk[a]; bd[b[m]] = True
if region == "nape":
    # the coordinator's "> 20 mm behind the face plane" counted from the face front (nose ~ n +4); his nape edge lies at
    # n -15.5 .. -21, v < -3 (below the ears) in this frame
    reg = (n < float(os.environ.get("S4D_NAPE_N", "-15.5"))) & (v < float(os.environ.get("S4D_NAPE_V", "-3")))
elif region == "temples":
    reg = (np.abs(u) > 6) & (v > -4.5) & (v < 6) & (n > -13)
else:
    raise SystemExit("region?")
seed = bd & reg
fr = np.zeros(len(F), bool)
if (GL & me).any() and FRB > 0:
    d, _ = cKDTree(V[np.unique(F[GL & me])]).query(c, distance_upper_bound=FRB + 0.6, workers=-1)
    fr = d < FRB + 0.1          # face centroid within the band (+ ~ half a face)
d, _ = cKDTree(c[seed]).query(c, distance_upper_bound=halo + 0.01, workers=-1)
zone = (d < halo) & me & np.isin(L, [v8.SKIN, v8.BLACK]) & ~prot & ~GL & ~fr & reg
Lc = L.copy(); Lc[GL | prot | fr] = 9
A = RL.build_avg_mat(len(V), F)
V2, F2, L2, par = RL.smooth_binary_contour(V, F, Lc, A, zone, smooth_iters=passes)
L2 = np.where(L2 == 9, L[par], L2)
ar = np.linalg.norm(np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]]), axis=1) / 2
Lp = L[par]
rep = dict(region=region, passes=passes, halo=halo, zone_faces=int(zone.sum()), seed_faces=int(seed.sum()),
           to_black_mm2=round(float(ar[(L2 == v8.BLACK) & (Lp == v8.SKIN)].sum()), 4),
           to_skin_mm2=round(float(ar[(L2 == v8.SKIN) & (Lp == v8.BLACK)].sum()), 4),
           other_changed_mm2=round(float(ar[(L2 != Lp) & ~np.isin(Lp, [0, 1])].sum()), 4))
print(json.dumps(rep), flush=True)
for kk in list(z):
    if kk in ("v", "f", "l"):
        continue
    arr = np.asarray(z[kk])
    if arr.ndim >= 1 and len(arr) == len(F):
        z[kk] = arr[par]
z.update(v=V2.astype(np.float32), f=F2.astype(np.int32), l=L2.astype(np.uint8))
np.savez(out, **z)
