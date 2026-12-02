import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / "scripts"))
import pause_plan as pp
import meshops
sys.argv = [sys.argv[0]]
exec(open(Path(__file__).resolve().parent / "parts_plan.py", encoding="utf-8").read().split("groups = [")[0])
_, area = meshops.face_normals_areas(V, F)
def test(who, lab2, label):
    m = P[who]; u, inv = np.unique(F[m], return_inverse=True); Fp = inv.reshape(-1, 3); Sp = lab2[m] + 1
    out = []
    for tilt in (-20.0, -25.0, -30.0, -34.5, -40.0):
        Vt = pp.tilt(V[u], tilt); r, lo, hi = pp.slot_ranges(Vt, Fp, Sp)
        slots, present = pp.band_counts(lo, hi, Sp, 0.2, 0.3, float(Vt[:, 2].max()))
        plan = pp.assign_heads_segments(r, 4, 0.3, 1.0) if present.sum(1).max() <= 4 else None
        out.append(f"{tilt:+.1f}: " + (f"{sum(sum(1 for a, b in zip(s[:-1], s[1:]) if a[2] != b[2]) for s in plan)} pause(s)" if plan else f"no ({present.sum(1).max()})"))
    print(f"{who} [{label}]  " + "  ".join(out))
# grandma: ankle skin (below the hem) prints white with the trousers
l2 = lab.copy(); ank = P["grandma"] & (zz < 18) & (lab == 0)
print(f"grandma ankle skin: {area[ank].sum():.1f} mm2")
l2[ank] = 2; test("grandma", l2, "ankle skin -> white")
l3 = l2.copy(); sh = P["grandma"] & (zz < 8) & (lab == 4); l3[sh] = 2
print(f"grandma shoes silver: {area[sh].sum():.1f} mm2"); test("grandma", l3, "+ shoes silver -> white")
# girl: black eyes print dark brown
g2 = lab.copy(); gb = P["girl"] & (lab == 1); print(f"girl black (eyes): {area[gb].sum():.1f} mm2")
g2[gb] = 5; test("girl", g2, "black eyes -> brown")
g3 = lab.copy(); hb = P["girl"] & (lab == 9) & (zz > 60); print(f"girl pink headband: {area[hb].sum():.1f} mm2")
g3[hb] = 5; test("girl", g3, "headband pink -> brown (hair)")
