"""Pause/head feasibility per person and per candidate grouping, at the print tilt (zero hand-paint goal)."""
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / "scripts"))
import pause_plan as pp
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import people  # noqa: E402
V, F, B, lab, c, P = people.load()          # person masks from person.npy (graph cut)
NAMES = people.NAMES
x, y, zz = c.T
import meshops  # noqa: E402
_, people_area = meshops.face_normals_areas(V, F)
groups = [["grandpa"], ["grandma"], ["dad"], ["girl"], ["mom"], ["boy"],
          ["grandma", "dad"], ["dad", "girl"], ["grandma", "girl"], ["grandma", "dad", "girl"], ["mom", "boy"]]
tilt = float(sys.argv[1]) if len(sys.argv) > 1 else -34.5
print(f"tilt {tilt}")
for gr in groups:
    m = np.zeros(len(F), bool)
    for g in gr: m |= P[g]
    u, inv = np.unique(F[m], return_inverse=True); Fp = inv.reshape(-1, 3); Sp = lab[m] + 1
    Vt = pp.tilt(V[u], tilt); r, lo, hi = pp.slot_ranges(Vt, Fp, Sp)
    slots, present = pp.band_counts(lo, hi, Sp, 0.2, 0.3, float(Vt[:, 2].max()))
    plan = pp.assign_heads_segments(r, 4, 0.3, 1.0) if present.sum(1).max() <= 4 else None
    if plan:
        pauses = sum(sum(1 for a, b in zip(s[:-1], s[1:]) if a[2] != b[2]) for s in plan)
        txt = f"FITS with {pauses} pause(s): " + " | ".join("T%d " % i + ">".join(NAMES[k - 1] for _, _, k in s) for i, s in enumerate(plan))
    else:
        k = present.sum(1); j = int(k.argmax()); zb = 0.2 * j
        txt = f"NO PLAN (max {k.max()} colours at tilted z {zb:.1f}: " + ", ".join(NAMES[slots[i] - 1] for i in np.flatnonzero(present[j])) + ")"
    ar = {NAMES[k]: float(people_area[m & (lab == k)].sum()) for k in range(len(NAMES)) if (m & (lab == k)).any()}
    print(f"  {'+'.join(gr):22s} {len(slots)} colours: {txt}")
    print("      " + "  ".join(f"{k} {v:.0f}" for k, v in sorted(ar.items(), key=lambda t: -t[1])))
