"""e2.py: snap (short reach) -> smooth cut WITHOUT valley pins, twice."""
import sys, numpy as np, time
sys.path[:0] = ["../../../../scripts/auto", "../../../../scripts", "../../../.."]
import clay_snap as CS, edge_cut as EC
def run(inp, out, reach, mu, sig, skip=()):
    z = dict(np.load(inp)); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64); cap = z["cap"].astype(bool)
    K = np.unique(L); pairs = {(int(a), int(b)) for a in K for b in K if a < b} - set(skip); t = time.time()
    L1, rep = CS.snap_region(V, F, L, ~cap, reach=reach, sigma=0.15, k0=0.4, stay=0.8, mu=mu, pairs=pairs, min_valley=0.0, min_gain=-1)
    par = np.arange(len(F)); L2 = L1
    for s, dr in sig:
        V, F, L2, p = EC.cut_region(V, F, L2, ~cap[par], sigma=s, drift=dr, band=max(0.8, 2.6 * s), crease_deg=181.0, valley_k0=0); par = par[p]
    np.savez(out, v=V, f=F, l=L2, cap=cap[par], parent=par); print(out, len(z["f"]), "->", len(F), round(time.time() - t), "s")
if __name__ == "__main__":
    run("gluesim/m_saint.npz", "edge/s2.npz", 0.55, 0.3, [(0.35, 0.3), (0.25, 0.15)], skip={(3, 4)})
    run("tseg2/f_cobra.npz", "edge/c2.npz", 0.55, 0.3, [(0.45, 0.35), (0.3, 0.15)])
