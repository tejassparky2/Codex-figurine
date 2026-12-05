"""compare two autocheck dirs per feature region (small_parts.json anchors/crops): findings, area, max."""
import json, sys, numpy as np
a, b = sys.argv[1], sys.argv[2]
cfg = json.load(open("small_parts.json"))
feats = cfg["features"] if isinstance(cfg["features"], list) else [dict(id=k, **v) for k, v in cfg["features"].items()]
def load(d, part):
    return json.load(open(f"{d}/ac_{part}.json"))["rounds"][0]
for part in ("bride", "groom"):
    A, B = load(a, part), load(b, part)
    fs = [f for f in feats if f.get("part", "bride") == part]
    def reg(f):
        p = np.array(f["at"])
        best = None
        for ft in fs:
            c = np.array(ft.get("crop_at", ft["at"])); r = ft.get("crop_r", ft.get("crop", 9))
            dd = np.linalg.norm(p - c)
            if dd <= r and (best is None or dd < best[1]): best = (ft["id"], dd)
        return best[0] if best else "outside"
    def summ(X):
        out = {}
        for f in X:
            k = (reg(f), f["kind"]); o = out.setdefault(k, [0, 0.0, 0.0])
            o[0] += 1; o[1] += f["area_mm2"]; o[2] = max(o[2], f["area_mm2"])
        return out
    sa, sb = summ(A), summ(B)
    print(f"== {part}: {len(A)} -> {len(B)}")
    for k in sorted(set(sa) | set(sb)):
        x = sa.get(k, [0, 0, 0]); y = sb.get(k, [0, 0, 0])
        if x[0] != y[0] or abs(x[1] - y[1]) > 0.01:
            print(f"  {k[0]:22s} {k[1]:7s} n {x[0]:3d} -> {y[0]:3d}  mm2 {x[1]:6.2f} -> {y[1]:6.2f}  max {x[2]:.2f} -> {y[2]:.2f}")
