"""Every colour boundary of a model, per label pair: edge length, wiggle (rad/mm: summed turning of the boundary
resampled every 0.1 mm, divided by its length), sawtooth spots (scripts/edge_sawtooth.py: deviation from the boundary
smoothed at sigma 0.15 mm; > 0.05 mm = the checker's limit, > 0.10 mm = would show at a 0.4 mm line), worst spots.
usage: edges_all.py model.npz out.json [zone x0,x1,y0,y1,z0,z1]"""
import sys, json, itertools
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT))
import edge_sawtooth as ES
from pipeline import boundary as B
N = ["skin", "black", "white", "gold", "green", "red"]
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
C = V[F].mean(1)
if len(sys.argv) > 3:
    x0, x1, y0, y1, z0, z1 = map(float, sys.argv[3].split(","))
    may = (C[:, 0] > x0) & (C[:, 0] < x1) & (C[:, 1] > y0) & (C[:, 1] < y1) & (C[:, 2] > z0) & (C[:, 2] < z1)
else:
    may = np.ones(len(F), bool)
ids = np.flatnonzero(may); topo = B.Topo(V, F, ids)
rep = {}
for a, b in itertools.combinations(range(6), 2):
    eid = B.pair_edges(topo, L[ids], a, b)
    if not len(eid): continue
    tot = 0.0; turn = 0.0; s05 = []; s10 = 0; dmax = 0.0
    for ch in B._chains(topo.ev[eid], topo.V):
        P = topo.V[ch]; closed = len(ch) > 3 and ch[0] == ch[-1]
        Q, ln = ES.resample(P, closed)
        if ln < 0.3: continue
        tot += ln
        R = Q[:: 5]                                    # 0.1 mm step
        if len(R) > 2:
            d = np.diff(R, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1), 1e-12)[:, None]
            turn += float(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1)).sum())
        G = gaussian_filter1d(Q, 0.15 / ES.STEP, axis=0, mode="wrap" if closed else "nearest")
        dev = np.linalg.norm(Q - G, axis=1)
        if not closed:
            ne = 3; dev[:ne] = 0; dev[-ne:] = 0
        dmax = max(dmax, float(dev.max()))
        bad = np.flatnonzero(dev > 0.05)
        for i in bad[np.argsort(-dev[bad])]:
            if any(np.linalg.norm(Q[i] - s[0]) < 0.15 for s in s05): continue
            s05.append((Q[i], float(dev[i])))
    s10 = [s for s in s05 if s[1] > 0.10]
    rep[f"{N[a]}|{N[b]}"] = dict(edge_mm=round(tot, 1), wiggle_rad_mm=round(turn / max(tot, 1e-9), 3), saw_gt005=len(s05),
                                 saw_gt010=len(s10), worst_dev=round(dmax, 3),
                                 worst=[[np.round(q, 2).tolist(), round(d, 3)] for q, d in sorted(s05, key=lambda t: -t[1])[:15]])
    r = rep[f"{N[a]}|{N[b]}"]
    print("%-12s edge %8.1f mm  wiggle %.3f rad/mm  saw>0.05 %4d  saw>0.10 %3d  worst %.3f" % (f"{N[a]}|{N[b]}", r["edge_mm"], r["wiggle_rad_mm"], r["saw_gt005"], r["saw_gt010"], r["worst_dev"]), flush=True)
json.dump(rep, open(sys.argv[2], "w"), indent=1)
