"""f3_stub.py IN OUT LINES.json [r=0.4] [feather=0.3] [wave=1.2] : flatten the tooth-stub clay under the new lash edge with the shared
scripts/auto/clay_smooth.smooth_along (vertices move only along the local normal; same triangles).  Lines = 3D points 0.14 mm under the edge (f1_edge)."""
import sys, json, numpy as np
from scipy.ndimage import median_filter
sys.path.insert(0, "C:/Users/tejas/Documents/figurines/scripts/auto"); import clay_smooth as cs
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); V0 = V.copy()
r, fe, wv = (float(sys.argv[i]) if len(sys.argv) > i else d for i, d in ((4, .4), (5, .3), (6, 1.2)))
for k, P in json.load(open(sys.argv[3])).items():
    P = np.array(P); M = median_filter(P, size=(5, 1), mode="nearest"); P = P[np.linalg.norm(P - M, axis=1) < 0.35]      # drop ray hits that jumped to another surface
    V = cs.smooth_along(V, F, P, r, fe, wv)
d = np.linalg.norm(V - V0, axis=1); m = d > 1e-6; L = z["l"]
print(f"moved {m.sum()} vertices, median {np.median(d[m]):.3f} p90 {np.percentile(d[m], 90):.3f} max {d.max():.3f} mm")
for lab, nm in ((2, "white"), (1, "black"), (0, "skin")):
    v = np.zeros(len(d), bool); v[F[L == lab].ravel()] = True; print(f"  {nm}: moved {int((m & v).sum())}, > 0.05 mm {int((d[v] > .05).sum())}, max {d[v].max():.3f}")
z["v"] = V.astype(z["v"].dtype); np.savez(sys.argv[2], **z)
