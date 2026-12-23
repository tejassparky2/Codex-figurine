"""colour_diff.py OLD.npz NEW.npz [--box x,y,z,hx,hy,hz] : what changed between two rounds, colour area by colour area, OUTSIDE the box that was meant to change; any line = look there
Run after every small fix (order 55, 2026-12-23: a teeth fix had turned 540 mm2 of the hand slots blue)."""
import argparse, sys; from pathlib import Path; import numpy as np
sys.path[:0] = [str(Path(__file__).resolve().parents[1])]; import npz_store  # noqa
from scipy.spatial import cKDTree
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("old"); ap.add_argument("new"); ap.add_argument("--box"); ap.add_argument("--limit", type=float, default=.3); A = ap.parse_args(); Q = []
for n in (A.old, A.new): z = np.load(n); v, f = z["v"].astype(float), z["f"]; Q.append((v[f].mean(1), np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2, z["l"].astype(int)))
(c0, a0, l0), (c1, a1, l1) = Q; out = np.ones(len(c1), bool)
if A.box: b = np.array([float(t) for t in A.box.split(",")]); out = (np.abs(c1 - b[:3]) > b[3:]).any(1)
d, i = cKDTree(c0).query(c1, workers=-1); bad = out & (l0[i] != l1) & (d < .3); far = out & (d > .4); tot = 0
print(f"clay moved outside the box: {a1[far].sum():.2f} mm2")
for k in np.unique(l0[i[bad]] * 100 + l1[bad]):
    m = bad & (l0[i] * 100 + l1 == k); s = a1[m].sum(); tot += s
    if s > A.limit: print(f"  colour {k // 100} -> {k % 100}: {s:.1f} mm2 around {np.round(np.median(c1[m], 0), 1).tolist()}")
print(f"colour changed outside the box: {tot:.2f} mm2 (edge noise is normal up to about 1)")
