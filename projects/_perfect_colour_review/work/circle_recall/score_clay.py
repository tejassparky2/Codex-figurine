import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from meshes import OUT, QPAL, registry
from run_all import slug

meshes, circles = registry()
R = {}
for p in meshes:
    f = OUT / "runs" / "clay_snap" / slug(p) / "result.json"
    if f.exists():
        R[p] = json.loads(f.read_text())


def F(p):
    r = R.get(p)
    return r["findings"] if r and r.get("ok") else None


def names(job):
    s = QPAL[job]
    if s.endswith(".json"):
        return json.loads(Path(s).read_text())["names"]
    return [x.split("=")[0] for x in s.split(",")]


res = json.loads((OUT / "results.json").read_text())
old = {(r["set"], r["id"]): r for r in res["circles"]}
rows = []
for c in circles:
    f = F(c["before"])
    lim = max(c["radius"] or 0, 1.0)
    row = dict(set=c["set"], id=c["id"], job=c["job"], feature=c["feature"], defect=c["defect"])
    if f is None:
        row["strict"] = row["spread"] = None
    else:
        P = np.array([x["at"] for x in f], float).reshape(-1, 3); sp = np.array([x.get("spread_mm", 0) for x in f])
        d = np.linalg.norm(P - np.asarray(c["at"]), axis=1) if len(P) else np.zeros(0)
        row["strict"] = bool((d <= lim).any()); row["spread"] = bool((d <= lim + sp).any())
        row["near_mm"] = round(float(d.min()), 2) if len(d) else None
    o = old[(c["set"], c["id"])]
    row["old_union"] = o["union"]
    row["new_union"] = bool(o["union"] or row["spread"])
    rows.append(row)


def tally(key, g):
    out = defaultdict(lambda: [0, 0])
    for r in rows:
        if r[key] is None:
            continue
        k = r[g] if g else "all"; out[k][1] += 1; out[k][0] += int(r[key])
    return {k: f"{a}/{b}" for k, (a, b) in sorted(out.items(), key=lambda kv: str(kv[0]))}


summ = {k: dict(all=tally(k, None)["all"], per_job=tally(k, "job"), per_feature=tally(k, "feature"),
                per_defect=tally(k, "defect")) for k in ("strict", "spread", "new_union")}
missed_hit = [r["id"] for r in rows if r["old_union"] is False and r["spread"]]
missed_hit_strict = [r["id"] for r in rows if r["old_union"] is False and r["strict"]]
# pairs
pairs = []
seen = set()
for c in circles:
    if not c["after"] or (c["before"], c["after"]) in seen:
        continue
    seen.add((c["before"], c["after"]))
    fb, fa = F(c["before"]), F(c["after"])
    if fb is None or fa is None:
        pairs.append(dict(before=c["before"], after=c["after"], error=True)); continue
    pairs.append(dict(set=c["set"], before=c["before"], after=c["after"],
                      n_before=len(fb), n_after=len(fa), mm2_before=round(sum(x["area_mm2"] for x in fb), 1),
                      mm2_after=round(sum(x["area_mm2"] for x in fa), 1),
                      note="white_tee_jeans AFTER is the 130 mm frame (areas x1.17)" if c["job"] == "white_tee_jeans" else ""))
ok = [p for p in pairs if "n_before" in p]
down_n = sum(p["n_after"] < p["n_before"] for p in ok); down_a = sum(p["mm2_after"] < p["mm2_before"] for p in ok)
# efficiency
bm = sorted({c["before"] for c in circles if F(c["before"]) is not None})
nb = sum(len(F(p)) for p in bm)
hits = sum(1 for r in rows if r["spread"]); hs = sum(1 for r in rows if r["strict"])
per_mesh = {p: dict(job=meshes[p]["job"], roles=sorted(meshes[p]["roles"]), rc=R[p].get("rc"),
                    runtime_s=R[p].get("runtime_s"), zone=R[p].get("zone"),
                    findings=len(F(p)) if F(p) is not None else None,
                    mm2=round(sum(x["area_mm2"] for x in F(p)), 1) if F(p) is not None else None,
                    error=R[p].get("error"), tail=R[p].get("tail", "")[-300:] if not R[p].get("ok") else None)
            for p in R}
acc = ["projects/couple_gown_sherwani/color_r8/out/groom.npz", "projects/couple_gown_sherwani/color_r8/out/bride.npz",
       "projects/football_dad_son/color_r1b/work/t14.npz"]
top = {}
for p in acc:
    nm = names(meshes[p]["job"])
    f = sorted(F(p) or [], key=lambda x: -x["area_mm2"])[:5]
    top[p] = [dict(at=x["at"], area_mm2=x["area_mm2"], spread_mm=x.get("spread_mm"),
                   paint=nm[x["paint"]] if x["paint"] < len(nm) else x["paint"],
                   clay_says=nm[x["clay_says"]] if x["clay_says"] < len(nm) else x["clay_says"]) for x in f]
out = dict(doc="clay_snap.py --dry --no-protect --findings, whole mesh. strict = centre within max(r,1.0); spread = "
               "within max(r,1.0)+spread_mm", summary=summ, old_missed_now_hit=missed_hit,
           old_missed_now_hit_strict=missed_hit_strict,
           efficiency=dict(before_meshes=len(bm), before_findings=nb, hits_spread=hits, hits_strict=hs,
                           findings_per_hit_spread=round(nb / hits, 1) if hits else None,
                           findings_per_hit_strict=round(nb / hs, 1) if hs else None),
           pairs=pairs, pairs_after_lt_before=dict(count=f"{down_n}/{len(ok)}", mm2=f"{down_a}/{len(ok)}"),
           per_mesh=per_mesh, top5_accepted=top, circles=rows)
res["clay_snap"] = out
(OUT / "results.json").write_text(json.dumps(res, indent=1, default=str))
print(json.dumps({k: v for k, v in out.items() if k not in ("circles", "per_mesh", "top5_accepted", "pairs")}, indent=1))
for p in pairs:
    print(p)
for p, v in per_mesh.items():
    print(p[-55:], v["findings"], v["mm2"], v["runtime_s"], v["rc"], v["zone"])
print(json.dumps(top, indent=0))
