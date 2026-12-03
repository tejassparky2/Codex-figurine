"""Copy finished colours from a whole-model npz onto the already split + scaled parts, by exact face match (the parts
are the same triangles, scaled 130/150; only the sole cut and the glue faces are new, and those keep their colour).
Saves re-running soles + parts (2-3 min) after a colour-only change.  Refuses when the match is not exact.
usage: relabel_parts.py whole/final_r2u.npz parts130_r2 parts130_r2u
"""
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

H = Path(__file__).resolve().parent
S = 130.0 / 150.0
w = np.load(H / sys.argv[1])
Vw, Fw, Lw = w["v"].astype(float) * S, w["f"].astype(np.int64), np.asarray(w["l"])
src, out = H / sys.argv[2], H / sys.argv[3]
# the sole cut lowers the model by the cut depth: match the tops (the highest part reaches the old top)
top = max(float(np.load(q)["v"][:, 2].max()) for q in src.glob("*.npz"))
dz = top - Vw[:, 2].max()
Vw[:, 2] += dz
print(f"z shift {dz:.3f} mm applied")
tree = cKDTree(Vw[Fw].mean(1))
out.mkdir(exist_ok=True)
for p in sorted(src.glob("*.npz")):
    z = dict(np.load(p))
    V, F = z["v"].astype(float), z["f"].astype(np.int64)
    d, j = tree.query(V[F].mean(1))
    cap = np.asarray(z.get("cap", np.zeros(len(F), bool))).astype(bool)
    ok = (d < 0.005) & ~cap
    real = ~cap & (V[F][:, :, 2].min(1) > 1.0)          # above the sole cut: every one of these must match
    miss = real & ~ok
    if miss.sum() > 0.001 * real.sum():
        raise SystemExit(f"{p.name}: {miss.sum()} faces above the sole cut have no exact match: re-run soles + parts")
    l = np.asarray(z["l"]).copy()
    changed = int((l[ok] != Lw[j[ok]]).sum())
    l[ok] = Lw[j[ok]]
    z["l"] = l.astype(np.asarray(z["l"]).dtype)
    np.savez(out / p.name, **z)
    print(f"{p.name}: {ok.sum():,} of {len(F):,} faces matched (max {d[ok].max():.4f} mm), {changed:,} recoloured, "
          f"unmatched above the sole cut {int(miss.sum())}")
