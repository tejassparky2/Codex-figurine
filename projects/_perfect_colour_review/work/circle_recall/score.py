"""Score circle recall + false-alarm load from runs/<checker>/<mesh>/result.json. Writes results.json."""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from meshes import OUT, registry  # noqa: E402
from run_all import slug  # noqa: E402

CHECKERS = ["qa_az", "wrong_colour", "hair_edge"]


def finding_sets(ck, res):
    """(all findings, 'strict' findings) with at + area.  strict: qa_az fail; wrong_colour printable & not hidden/
    declared; hair_edge all spots."""
    F = res.get("findings", [])
    out_all, out_strict = [], []
    for f in F:
        at = f.get("at")
        if at is None:
            continue
        if ck == "qa_az":
            area = f.get("extra", {}).get("mm2") if isinstance(f.get("extra"), dict) else None
            if area is None and f.get("check") == "islands":
                area = f.get("value")
            strict = bool(f.get("fail"))
            kind = f.get("check")
        elif ck == "wrong_colour":
            area = f.get("mm2"); kind = f.get("check")
            strict = bool(f.get("printable")) and not f.get("hidden") and not f.get("declared")
        else:
            area = f.get("area_mm2", f.get("mm2")); kind = f.get("kind"); strict = True
        rec = dict(at=at, area=area, kind=kind)
        out_all.append(rec)
        if strict:
            out_strict.append(rec)
    return out_all, out_strict


def main():
    meshes, circles = registry()
    R = {}
    for ck in CHECKERS:
        for p in meshes:
            f = OUT / "runs" / ck / slug(p) / "result.json"
            if f.exists():
                R[(ck, p)] = json.loads(f.read_text())
    # ---- recall
    rows = []
    for c in circles:
        lim = max(c["radius"] or 0.0, 1.0)
        row = dict({k: c[k] for k in ("set", "job", "round", "id", "note", "feature", "defect", "part", "radius")},
                   lim_mm=lim, before=c["before"])
        for ck in CHECKERS:
            r = R.get((ck, c["before"]))
            if r is None or not r.get("ok"):
                row[ck] = None; row[ck + "_strict"] = None; row[ck + "@1.5"] = None; continue
            fa, fs = finding_sets(ck, r)
            for nm, S in (("", fa), ("_strict", fs)):
                P = np.array([x["at"] for x in S], float).reshape(-1, 3)
                d = np.linalg.norm(P - np.asarray(c["at"], float), axis=1) if len(P) else np.zeros(0)
                hit = d <= lim
                row[ck + nm] = bool(hit.any())
                row[ck + nm + "_near_mm"] = round(float(d.min()), 2) if len(d) else None
                if nm == "":
                    row[ck + "_kinds"] = sorted(set(str(S[i]["kind"]) for i in np.flatnonzero(hit)))
                    row[ck + "@1.5"] = bool((d <= max(c["radius"] or 0.0, 1.5)).any())
        ran = [ck for ck in CHECKERS if row[ck] is not None]
        row["union"] = any(row[ck] for ck in ran) if ran else None
        row["union_strict"] = any(row[ck + "_strict"] for ck in ran) if ran else None
        row["union@1.5"] = any(row[ck + "@1.5"] for ck in ran) if ran else None
        row["checkers_run"] = ran
        rows.append(row)

    def tally(key, group):
        out = defaultdict(lambda: [0, 0])
        for r in rows:
            if r[key] is None:
                continue
            g = r[group] if group else "all"
            out[g][1] += 1; out[g][0] += int(r[key])
        return {k: f"{v[0]}/{v[1]}" for k, v in sorted(out.items(), key=lambda kv: str(kv[0]))}

    summary = {}
    for key in CHECKERS + ["union"]:
        for sfx in ("", "_strict", "@1.5"):
            k = key + sfx
            summary[k] = dict(all=tally(k, None)["all"] if tally(k, None) else "0/0", per_job=tally(k, "job"),
                              per_feature=tally(k, "feature"), per_defect=tally(k, "defect"))
    # ---- load per mesh
    load = []
    for p, m in meshes.items():
        row = dict(mesh=p, job=m["job"], roles=sorted(m["roles"]))
        for ck in CHECKERS:
            r = R.get((ck, p))
            if r is None:
                row[ck] = None; continue
            if not r.get("ok"):
                row[ck] = dict(error=r.get("error"), rc=r.get("rc"), tail=r.get("tail", "")[-400:]); continue
            fa, fs = finding_sets(ck, r)
            ar = [x["area"] for x in fa if isinstance(x["area"], (int, float))]
            ars = [x["area"] for x in fs if isinstance(x["area"], (int, float))]
            row[ck] = dict(findings=len(fa), strict=len(fs), area_mm2=round(sum(ar), 2) if ar else None,
                           strict_area_mm2=round(sum(ars), 2) if ars else None,
                           n_with_area=len(ar), runtime_s=round(r.get("runtime_s", r.get("wall_s", 0)), 1),
                           source=r.get("source", "run 2026-12-15"))
        load.append(row)
    # findings per circle hit (before meshes only)
    eff = {}
    for ck in CHECKERS:
        for sfx in ("", "_strict"):
            bm = sorted({r["before"] for r in rows if r[ck] is not None})
            nf = 0
            for p in bm:
                lr = next(x for x in load if x["mesh"] == p)[ck]
                if isinstance(lr, dict) and "findings" in lr:
                    nf += lr["findings" if sfx == "" else "strict"]
            hits = sum(1 for r in rows if r[ck + sfx])
            n = sum(1 for r in rows if r[ck + sfx] is not None)
            afm = [x for x in load if "after" in x["roles"] and isinstance(x[ck], dict) and "findings" in x[ck]]
            na = sum(x[ck]["findings" if sfx == "" else "strict"] for x in afm)
            eff[ck + sfx] = dict(before_meshes=len(bm), before_findings=nf, circles_hit=hits, circles=n,
                                 findings_per_hit=round(nf / hits, 1) if hits else None,
                                 after_meshes=len(afm), after_findings=na,
                                 after_findings_per_mesh=round(na / len(afm), 1) if afm else None)
    missed = [dict(id=r["id"], job=r["job"], set=r["set"], note=r["note"], feature=r["feature"], defect=r["defect"],
                   radius=r["radius"], near={ck: r.get(ck + "_near_mm") for ck in CHECKERS})
              for r in rows if r["union"] is False]
    res = dict(doc="circle recall of existing checkers; HIT = a finding within max(radius,1.0 mm) of the circle "
                   "centre on the BEFORE mesh. '' = any listed finding; '_strict' = qa_az fail / wrong_colour "
                   "printable & not hidden/declared / hair_edge spots.",
               n_circles=len(rows), summary=summary, efficiency=eff, missed_union=missed, circles=rows, meshes=load)
    (OUT / "results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(dict(summary={k: v["all"] for k, v in summary.items()}, efficiency=eff), indent=1))


if __name__ == "__main__":
    main()
