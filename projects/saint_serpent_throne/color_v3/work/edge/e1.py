"""e1.py: colour edges onto the sculpted line (clay_snap), then a smooth cut (edge_cut).  Only labels + triangles on the edge change; joint faces (cap) locked."""
import sys, numpy as np, time
sys.path[:0] = ["../../../../scripts/auto", "../../../../scripts", "../../../.."]
import clay_snap as CS, edge_cut as EC
def run(inp, out, reach, sigma, k0, stay, cs, drift, skip=()):
    z = dict(np.load(inp)); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64); cap = z["cap"].astype(bool); free = ~cap
    K = np.unique(L); pairs = {(int(a), int(b)) for a in K for b in K if a < b} - set(skip); t = time.time()
    L1, rep = CS.snap_region(V, F, L, free, reach=reach, sigma=sigma, k0=k0, stay=stay, mu=0.15, pairs=pairs, min_valley=0.0, min_gain=-1)
    print("snap", round(time.time() - t), "s", (L1 != L).sum(), "faces"); np.save(out[:-4] + "_snap.npy", L1)
    V2, F2, L2, par = EC.cut_region(V, F, L1, free, sigma=cs, drift=drift, band=0.8)
    np.savez(out, v=V2, f=F2, l=L2, cap=cap[par], parent=par); print(out, len(F), "->", len(F2), round(time.time() - t), "s")
if __name__ == "__main__":
    run("gluesim/m_saint.npz", "edge/s1.npz", 0.8, 0.15, 0.4, 0.8, 0.3, 0.4, skip={(3, 4)})
    run("tseg2/f_cobra.npz", "edge/c1.npz", 0.8, 0.15, 0.4, 0.8, 0.35, 0.45)
