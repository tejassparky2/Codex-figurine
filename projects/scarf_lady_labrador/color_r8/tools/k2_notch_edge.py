"""k2_notch_edge.py IN.npz OUT.npz [x,y,z] [R=0.8] [SIGMA=0.12] [DRIFT=0.15] : r8k, rebuild the skin|black edge across the V notch on her right brow top
with scripts/auto/edge_cut.cut_region (crease pins off, as the beach-couple edge_all) on the faces within R mm of the notch only.  The notch = long skin
slivers from the cut (one vertex dipping ~0.1 mm into the brow, longest edge 0.75-0.8 mm) picked by k1_notch.py; relabelling them whole would put black
0.2 mm onto the forehead, so the edge is re-cut along a smoothed line instead."""
import sys, numpy as np
R_ = "C:/Users/tejas/Documents/figurines"; sys.path[:0] = [R_, R_ + "/scripts", R_ + "/scripts/auto", R_ + "/projects/saint_serpent_throne/color_v3/work/tools", R_ + "/projects/saint_serpent_throne/color_v3/work"]
import edge_cut as EC
c = np.array([float(t) for t in (sys.argv[3] if len(sys.argv) > 3 else "-37.2,-41.72,124.07").split(",")]); RAD = float(sys.argv[4]) if len(sys.argv) > 4 else 0.8
S = float(sys.argv[5]) if len(sys.argv) > 5 else 0.12; D = float(sys.argv[6]) if len(sys.argv) > 6 else 0.15
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16); ex = {k: z[k] for k in z.files if k not in ("v", "f", "l")}
fk = [k for k in ex if len(ex[k]) == len(F)]
free = np.linalg.norm(V[F].mean(1) - c, axis=1) < RAD; free &= np.isin(L, (0, 1))
V2, F2, L2, p = EC.cut_region(V, F, L, free, sigma=S, drift=D, band=max(.4, 2.6 * S), crease_deg=181., valley_k0=0)
out = {"v": V2, "f": F2.astype(np.int32), "l": L2.astype(np.int16)}
for k in ex: out[k] = ex[k][p] if k in fk else ex[k]
np.savez(sys.argv[2], **out); print("faces", len(F), "->", len(F2), "free", int(free.sum()))
