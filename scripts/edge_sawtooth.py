"""edge_sawtooth: does a colour edge look smooth up close, and is every clay piece coloured whole?

Owner 2026-12-08 (football boy's teeth in Orca, circled spikes along the crown edges): "Checker not detecting not
smooth and not colored fully properly". The object checker's wiggle (rad/mm) mixes the real shape of an edge (crown
scallops) with triangle-scale zigzag, so a scalloped tooth row passed with a sawtooth on it (and loosening max_wiggle to
pass the intended scallops hid it). This check separates the two scales.

1. SAWTOOTH: every a|b boundary chain inside the zone is resampled every 0.02 mm and smoothed along its arc length
   (Gaussian, --sigma mm: removes zigzag shorter than ~2.5 sigma, keeps scallops and corners larger than that). The
   distance from the chain to its smoothed self is the sawtooth. A spot fails where it exceeds --max-dev mm; spots
   closer than 0.15 mm count once. Chain ends (0.06 mm) are skipped (they end on another colour).
2. COVERAGE (--crease DEG): the zone is split into clay pieces along concave creases > DEG (the crowns of a tooth
   row, buttons...). A piece of area < --piece-max mm2 that holds colour a must be a for >= --cover of its area:
   anything between --part-min and --cover is "not coloured fully".

usage: edge_sawtooth.py model.npz --zone x0,x1,y0,y1,z0,z1 --a 2 --b 0 [--sigma 0.15] [--max-dev 0.05]
       [--crease 10 --piece-max 6 --cover 0.98 --part-min 0.05] [--json out.json] [--name teeth]
exit 0 = PASS, 1 = FAIL. The npz frame is the exported 3MF frame (v, f, l per face)."""
import argparse, json, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import boundary as B

STEP = 0.02


def resample(P, closed):
    if closed and np.linalg.norm(P[0] - P[-1]) > 1e-9:
        P = np.r_[P, P[:1]]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; ln = float(s[-1])
    n = max(int(ln / STEP), 3)
    t = np.linspace(0, ln, n, endpoint=not closed)
    return np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1), ln


def sawtooth(V, F, L, may, a, b, sigma, max_dev, min_len=0.3):
    ids = np.flatnonzero(may)
    topo = B.Topo(V, F, ids)
    eid = B.pair_edges(topo, L[ids].astype(np.int64), a, b)
    spots, chains = [], []
    if not len(eid):
        return spots, chains
    for ch in B._chains(topo.ev[eid], topo.V):
        P = topo.V[ch]; closed = len(ch) > 3 and ch[0] == ch[-1]
        Q, ln = resample(P, closed)
        if ln < min_len:
            continue
        G = gaussian_filter1d(Q, sigma / STEP, axis=0, mode="wrap" if closed else "nearest")
        dev = np.linalg.norm(Q - G, axis=1)
        if not closed:
            ne = max(2, int(0.06 / STEP)); dev[:ne] = 0; dev[-ne:] = 0
        chains.append(dict(length=round(ln, 2), max_dev=round(float(dev.max()), 3),
                           p95=round(float(np.percentile(dev, 95)), 3), mid=np.round(Q[len(Q) // 2], 2).tolist()))
        bad = np.flatnonzero(dev > max_dev)
        last = None
        for i in bad[np.argsort(-dev[bad])]:
            if any(np.linalg.norm(Q[i] - np.array(s["at"])) < 0.15 for s in spots):
                continue
            spots.append(dict(at=np.round(Q[i], 3).tolist(), dev=round(float(dev[i]), 3)))
    return spots, chains


def crease_pieces(V, F, may, crease):
    """faces of `may` split into clay pieces along concave creases > crease deg -> ids, cc (piece per id), area A, centroid C"""
    C = V[F].mean(1); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    A = 0.5 * np.linalg.norm(N, axis=1); N /= np.maximum(2 * A, 1e-12)[:, None]
    ids = np.flatnonzero(may); loc = -np.ones(len(F), np.int64); loc[ids] = np.arange(len(ids)); Fs = F[ids]
    E = np.sort(np.concatenate([Fs[:, [0, 1]], Fs[:, [1, 2]], Fs[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(ids)), 3)
    o = np.lexsort((E[:, 1], E[:, 0])); E = E[o]; fid = fid[o]; same = (E[1:] == E[:-1]).all(1)
    fa = ids[fid[:-1][same]]; fb = ids[fid[1:][same]]
    ang = np.degrees(np.arccos(np.clip((N[fa] * N[fb]).sum(1), -1, 1)))
    conc = (((C[fb] - C[fa]) * N[fa]).sum(1) > 0) | (((C[fa] - C[fb]) * N[fb]).sum(1) > 0)
    ok = ~(conc & (ang > crease))
    G = sp.coo_matrix((np.ones(ok.sum() * 2), (np.r_[loc[fa[ok]], loc[fb[ok]]], np.r_[loc[fb[ok]], loc[fa[ok]]])),
                      shape=(len(ids),) * 2)
    n, cc = connected_components(G, directed=False)
    return ids, cc, n, A, C


def coverage(V, F, L, may, a, crease, piece_max, cover, part_min):
    ids, cc, n, A, C = crease_pieces(V, F, may, crease)
    ar = np.bincount(cc, weights=A[ids], minlength=n); wa = np.bincount(cc, weights=A[ids] * (L[ids] == a), minlength=n)
    fr = wa / np.maximum(ar, 1e-12)
    bad = np.flatnonzero((ar < piece_max) & (fr >= part_min) & (fr < cover))
    out = []
    for j in bad[np.argsort(-(ar[bad] - wa[bad]))]:
        m = ids[cc == j]; mm = m[L[m] != a]
        out.append(dict(at=np.round(np.average(C[mm], axis=0, weights=A[mm]), 3).tolist(), piece_mm2=round(float(ar[j]), 3),
                        coloured=round(float(fr[j]), 3), missing_mm2=round(float(ar[j] - wa[j]), 3)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model"); ap.add_argument("--zone", required=True)
    ap.add_argument("--a", type=int, required=True); ap.add_argument("--b", type=int, required=True)
    ap.add_argument("--sigma", type=float, default=0.15); ap.add_argument("--max-dev", type=float, default=0.05)
    ap.add_argument("--crease", type=float, default=None); ap.add_argument("--piece-max", type=float, default=6.0)
    ap.add_argument("--cover", type=float, default=0.98); ap.add_argument("--part-min", type=float, default=0.05)
    ap.add_argument("--json", default=None); ap.add_argument("--name", default="zone")
    g = ap.parse_args()
    z = np.load(g.model); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    x0, x1, y0, y1, z0, z1 = map(float, g.zone.split(","))
    C = V[F].mean(1)
    may = (C[:, 0] > x0) & (C[:, 0] < x1) & (C[:, 1] > y0) & (C[:, 1] < y1) & (C[:, 2] > z0) & (C[:, 2] < z1)
    spots, chains = sawtooth(V, F, L, may, g.a, g.b, g.sigma, g.max_dev)
    cov = coverage(V, F, L, may, g.a, g.crease, g.piece_max, g.cover, g.part_min) if g.crease else []
    rep = dict(name=g.name, model=g.model, sigma=g.sigma, max_dev=g.max_dev, sawtooth_spots=len(spots),
               edge_mm=round(sum(c["length"] for c in chains), 2), worst_dev=max([c["max_dev"] for c in chains], default=0),
               part_coloured_pieces=len(cov), missing_mm2=round(sum(c["missing_mm2"] for c in cov), 3),
               spots=spots[:40], pieces=cov[:40], chains=chains)
    ok = not spots and not cov
    print(f"{'PASS' if ok else 'FAIL'}  {g.name}: {len(spots)} sawtooth spot(s) > {g.max_dev} mm (worst {rep['worst_dev']} "
          f"mm over {rep['edge_mm']} mm of edge), {len(cov)} clay piece(s) not coloured fully ({rep['missing_mm2']} mm2)")
    for s in spots[:12]:
        print(f"   saw  {s['at']}  {s['dev']} mm")
    for c in cov[:12]:
        print(f"   part {c['at']}  piece {c['piece_mm2']} mm2, {100 * c['coloured']:.0f} % coloured, {c['missing_mm2']} mm2 missing")
    if g.json:
        json.dump(rep, open(g.json, "w"), indent=1)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
