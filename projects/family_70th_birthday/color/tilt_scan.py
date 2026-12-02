"""Scan print tilt per person: feasible head plans, pause count, and the colliding colours."""
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / "scripts"))
import pause_plan as pp
sys.argv = [sys.argv[0]]
exec(open(Path(__file__).resolve().parent / "parts_plan.py", encoding="utf-8").read().split("groups = [")[0])
for who in ("grandma", "girl"):
    m = P[who]; u, inv = np.unique(F[m], return_inverse=True); Fp = inv.reshape(-1, 3); Sp = lab[m] + 1
    print(f"== {who} ==")
    for tilt in list(np.arange(0, -61, -5.0)) + [10.0, 20.0]:
        Vt = pp.tilt(V[u], tilt); r, lo, hi = pp.slot_ranges(Vt, Fp, Sp)
        slots, present = pp.band_counts(lo, hi, Sp, 0.2, 0.3, float(Vt[:, 2].max()))
        cnt = present.sum(1)
        plan = pp.assign_heads_segments(r, 4, 0.3, 1.0) if cnt.max() <= 4 else None
        if plan:
            pauses = sum(sum(1 for a, b in zip(s[:-1], s[1:]) if a[2] != b[2]) for s in plan)
            print(f"  tilt {tilt:+5.1f}: FITS, {pauses} pause(s)")
        else:
            j = int(np.argmax(cnt)); ks = [NAMES[int(slots[i]) - 1] for i in range(len(slots)) if present[j, i]]
            bad = np.flatnonzero(cnt > 4)
            print(f"  tilt {tilt:+5.1f}: no plan; {cnt.max()} colours at z {j*0.2:.1f} ({', '.join(ks)}); over-full {len(bad)*0.2:.1f} mm of height"
                  if cnt.max() > 4 else f"  tilt {tilt:+5.1f}: max 4 but scheduling failed")
