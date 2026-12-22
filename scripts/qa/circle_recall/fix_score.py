"""fix_score.py: does an automatic repair make the paint at the owner's circles like the mesh that was accepted there later?
For every circle with a mesh before (he circled it) and after (the fix): share of the area inside the circle whose colour equals the AFTER mesh,
for the paint as it was and after scripts/auto/fix_spot.py; the same repair run on the AFTER mesh must change nothing (harm).
  python fix_score.py [--keep .05] [--grow 2.5] [--sigma .12] [--floor .03] [--json OUT]      about 1 min, one process per mesh pair"""
import argparse, json, sys, time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
H = Path(__file__).parent; sys.path[:0] = [str(H), str(H.parents[1]), str(H.parents[1] / "auto"), str(H.parent)]
from judge_sheets import absn, exists  # noqa: E402
from meshes import registry  # noqa: E402


def one(job):
    (b, a), C, kw = job
    import npz_store  # noqa: F401
    from fix_spot import Fixer
    from scipy.spatial import cKDTree
    kw = dict(kw); sig = kw.pop("sigma"); B, A = [np.load(absn(p)) for p in (b, a)]; out = []
    fb, fa = Fixer(B["v"], B["f"], B["l"], sig), Fixer(A["v"], A["f"], A["l"], sig)
    if fb.L.max() > 60 or fa.L.max() > 60: return out
    for c in C:
        at = np.array(c["at"], float); r = float(np.clip(c["radius"] or 1., 1., 2.5)); i = np.array(fb.tree.query_ball_point(at, r), int)
        if len(i) < 10: continue
        d, j = fa.tree.query(fb.cen[i]); ok = (d < .25) & ((fb.n[i] * fa.n[j]).sum(1) > .3); w = fb.area[i][ok]
        if w.sum() < .2: continue
        want = fa.L[j[ok]]; L0 = fb.L.copy(); o = fb.solve(at, r, **kw); s0 = float((w * (L0[i[ok]] == want)).sum() / w.sum()); s1 = float((w * (fb.L[i[ok]] == want)).sum() / w.sum()); fb.L = L0
        LA = fa.L.copy(); h = fa.solve(at, r, **kw); fa.L = LA
        out.append(dict(set=c["set"], id=c["id"], job=c["job"], feature=c["feature"], defect=c["defect"], before=round(s0, 4), fixed=round(s1, 4), mm2=o.get("mm2", 0), harm_mm2=h.get("mm2", 0), circle_mm2=round(float(w.sum()), 2)))
    return out


def run(a):
    _, C = registry(); by = defaultdict(list)
    for c in C:
        if c["before"] and c["after"] and c["before"] != c["after"] and exists(c["before"]) and exists(c["after"]): by[(c["before"], c["after"])].append(c)
    kw = dict(keep=a.keep, grow=a.grow, sigma=a.sigma, floor=a.floor); J = sorted(((k, v, kw) for k, v in by.items()), key=lambda x: -len(x[1])); R = []
    with ProcessPoolExecutor(a.jobs) as ex:
        for r in ex.map(one, J): R += r
    return R


def table(R):
    D = [r for r in R if r["before"] < .98]; b = np.array([r["before"] for r in D]); f = np.array([r["fixed"] for r in D]); w = np.array([r["circle_mm2"] for r in D]); wrong0 = ((1 - b) * w).sum(); wrong1 = ((1 - f) * w).sum()
    return dict(circles=len(R), with_wrong_paint=len(D), better=int((f > b + .01).sum()), same=int((abs(f - b) <= .01).sum()), worse=int((f < b - .01).sum()), nearly_right=int((f >= .97).sum()), wrong_mm2=[round(float(wrong0), 1), round(float(wrong1), 1)],
                harm_on_accepted_mm2=round(float(sum(r["harm_mm2"] for r in R)), 1), harm_circles=int(sum(r["harm_mm2"] > .3 for r in R)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--keep", type=float, default=.05); p.add_argument("--grow", type=float, default=2.5); p.add_argument("--sigma", type=float, default=.12); p.add_argument("--floor", type=float, default=.03); p.add_argument("--jobs", type=int, default=5); p.add_argument("--json"); a = p.parse_args()
    t = time.time(); R = run(a); print(json.dumps(table(R)), round(time.time() - t), "s")
    if a.json: Path(a.json).write_text(json.dumps(R, indent=0))
