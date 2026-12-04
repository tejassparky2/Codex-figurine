"""Which boundary chains make a clean_boundary fixture fail: per chain length, centroid, rms, wiggle; and islands.
usage: bdiag.py part.npz FIXTURE_ID_PREFIX [circles.json]"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline import boundary as B
from pipeline import fixtures as FX

NAMES = {"skin": 0, "black": 1, "white": 2, "gold": 3, "purple": 4}

if __name__ == "__main__":
    z = np.load(sys.argv[1]); V, F, L = z["v"].astype(np.float64), z["f"].astype(np.int64), z["l"].astype(np.int64)
    circ = json.load(open(sys.argv[3] if len(sys.argv) > 3 else Path(__file__).resolve().parents[1] / "circles.json"))
    fx = [f for f in circ["fixtures"] if f["id"].startswith(sys.argv[2])][0]

    class M: pass
    m = M(); m.V, m.F, m.L = V, F, L
    ids = FX._judged(m, fx)
    topo = B.Topo(V, F, ids)
    e = fx["expect"]; cols = e["colours"]
    Ls = L[ids]
    cc, ca, col = B.components(topo, Ls)
    nb = np.bincount(np.r_[topo.fa, topo.fb], minlength=topo.nf)
    edge_comp = np.unique(cc[nb < 3])
    C = V[F[ids]].mean(1)
    for k in range(len(ca)):
        if ca[k] < FX.ISLAND_MM2 and ca[k] > FX.SPECK_FLOOR_MM2 and k not in edge_comp:
            print(f"island colour {col[k]} {ca[k]:.3f} mm2 at {C[cc == k].mean(0).round(2).tolist()}")
    a_, b_ = NAMES[cols[0]], NAMES[cols[1]]
    eid = B.pair_edges(topo, Ls, a_, b_)
    ev = topo.ev[eid]
    nrm_e = topo.normal[topo.fa[eid]] + topo.normal[topo.fb[eid]]
    vn = np.zeros((len(topo.V), 3)); np.add.at(vn, ev[:, 0], nrm_e); np.add.at(vn, ev[:, 1], nrm_e)
    for ch in B._chains(ev, topo.V):
        closed = len(ch) > 3 and ch[0] == ch[-1]
        P = topo.V[ch[:-1] if closed else ch]
        if closed: P = np.r_[P, P[:1]]
        ln = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
        if ln < B.MIN_CHAIN:
            print(f"fragment {ln:.2f} mm at {P.mean(0).round(2).tolist()}"); continue
        n = vn[ch].sum(0); n /= max(np.linalg.norm(n), 1e-12)
        length, rms, t_abs, t_net = B.chain_stats(P, n, closed)
        print(f"chain {length:.2f} mm at {P.mean(0).round(2).tolist()} from {P[0].round(2).tolist()} to {P[-1].round(2).tolist()}: "
              f"rms {rms:.3f} wiggle {max(t_abs - t_net, 0) / max(length, 1e-9):.3f}")
