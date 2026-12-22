"""t7_stripes.py IN.npz OUT.npz SIGMA : r8c, the scarf stripe edges (yellow / grey / blue) were saw-toothed by 0.2-0.3 mm (autocheck
strands 2.8 / 1.5 / 1.3 mm2, work/find_ac.jpg).  scripts/auto/edge_cut.py as-is changed nothing there: it pins faces beside a clay crease,
and every stripe edge sits on the knitted seam groove.  READ_FIRST_TOOLS sec. 2 (jagged edge): edge_cut with crease_deg=181, valley_k0=0.
This calls edge_cut.cut_region with those two numbers, scarf box only, stripe pairs only."""
import sys
import numpy as np
R = "C:/Users/tejas/Documents/figurines"; sys.path[:0] = [R + "/scripts/auto", R + "/scripts"]
import edge_cut as EC
SIG = float(sys.argv[3]) if len(sys.argv) > 3 else 0.4
z = dict(np.load(sys.argv[1])); V, F, L = z["v"].astype(np.float64), z["f"].astype(np.int64), z["l"].astype(np.int64)
C = V[F].mean(1); q = np.array([-48, -12, -42, -8, 30, 112.]).reshape(3, 2); free = ((C >= q[:, 0]) & (C <= q[:, 1])).all(1) & ~z["protect"].astype(bool)
pairs = {(3, 4), (3, 5), (4, 5)}
V2, F2, L2, par = EC.cut_region(V, F, L, free, sigma=SIG, drift=0.45, band=0.9, pairs=pairs, crease_deg=181.0, valley_k0=0.0)
nF = len(F); out = {}
for k, v in z.items():
    if k in ("v", "f", "l", "parent"): continue
    out[k] = v[par] if getattr(v, "shape", None) and len(v) == nF else v
out.update(v=V2, f=F2.astype(z["f"].dtype), l=L2.astype(z["l"].dtype), parent=z["parent"][par] if "parent" in z else par)
A0 = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
print(f"faces {nF} -> {len(F2)}"); np.savez(sys.argv[2], **out)
