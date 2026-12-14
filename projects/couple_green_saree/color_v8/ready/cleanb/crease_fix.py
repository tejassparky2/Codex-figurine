"""Halo fix by clay pieces: the zone is split along concave creases > DEG (scripts/edge_sawtooth.crease_pieces); in a
piece whose paint is >= SHARE one host label (cloth / skin), the minority FROM-label faces (default gold) take the
host label: a flat gold skirt painted onto the cloth beyond the bangle's crease.  Pieces holding mostly gold are left.
usage: crease_fix.py in.npz out.npz --zone x0,x1,y0,y1,z0,z1 [--deg 25] [--share 0.8] [--from 3] [--hosts 0,4,5]
       [--maxfix 3.0]  (a piece's minority over maxfix mm2 is left: not a halo)"""
import sys, json, argparse
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "scripts"))
import edge_sawtooth as ES
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--zone", required=True)
ap.add_argument("--deg", type=float, default=25); ap.add_argument("--share", type=float, default=0.8)
ap.add_argument("--from", dest="frm", type=int, default=3); ap.add_argument("--hosts", default="0,4,5")
ap.add_argument("--maxfix", type=float, default=3.0)
a = ap.parse_args()
z = dict(np.load(a.inp)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
C = V[F].mean(1); x0, x1, y0, y1, z0, z1 = map(float, a.zone.split(","))
may = (C[:, 0] > x0) & (C[:, 0] < x1) & (C[:, 1] > y0) & (C[:, 1] < y1) & (C[:, 2] > z0) & (C[:, 2] < z1)
ids, cc, n, A, Cc = ES.crease_pieces(V, F, may, a.deg)
hosts = [int(t) for t in a.hosts.split(",")]
tot = np.bincount(cc, weights=A[ids], minlength=n)
fixed = 0.0; nf = 0; rows = []
for h in hosts:
    wh = np.bincount(cc, weights=A[ids] * (L[ids] == h), minlength=n)
    wf = np.bincount(cc, weights=A[ids] * (L[ids] == a.frm), minlength=n)
    for p in np.flatnonzero((wh >= a.share * tot) & (wf > 0) & (wf <= a.maxfix)):
        m = ids[(cc == p) & (L[ids] == a.frm)]
        L[m] = h; fixed += A[m].sum(); nf += len(m)
        rows.append((h, round(float(A[m].sum()), 3), np.round(Cc[m].mean(0), 1).tolist(), round(float(tot[p]), 1)))
print("pieces", n, "fixed faces", nf, "area %.2f mm2" % fixed)
for r in sorted(rows, key=lambda r: -r[1])[:25]: print("  ->%d %.3f mm2 at %s (piece %.1f mm2)" % r)
z["l"] = L.astype(z["l"].dtype); np.savez(a.out, **z)
