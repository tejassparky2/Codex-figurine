"""Calibrate qa_az on the owner's past circles (scripts/qa_az/fixtures.json). READ-ONLY on the job folders.

usage: python -m qa_az.calibrate [--cache DIR] [--checks fast|all|a,b] [--only NAME_SUBSTR] [--report OUT.md]
         [--sweep]   (run from scripts/: cd scripts; python -m qa_az.calibrate ...)

For every set: run the checks on each REJECTED npz (cached per mesh + check list) and count how many circles have a
failing finding within max(1.5 mm, circle radius) (recall, per check and overall, and within the top 5 / top 20 of the
ranking); run them on the FIXED / ACCEPTED npz and count failing findings (false alarms on accepted rounds; on a fixed
round, findings still near a circle = the circle was not really fixed or a false alarm).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))

from qa_az.runner import run, load_config, FAST, DEFAULT_ORDER  # noqa: E402
from qa_az.core import Finding, spots  # noqa: E402


def circles_of(s):
    """{part: [(id, at, radius, note)]}"""
    out = {}
    if "circles" in s:
        d = json.loads((ROOT / s["circles"]).read_text())
        for x in d["fixtures"]:
            if any(x["id"].startswith(p) for p in s["ids"]):
                part = x.get("part") or "all"
                out.setdefault(part, []).append((x["id"], x["at"], float(x.get("radius", 0.5)), x.get("note", "")))
    if "circles_list" in s:
        for part, p in s["circles_list"].items():
            for x in json.loads((ROOT / p).read_text()):
                out.setdefault(part, []).append((x["name"], x["at"], float(x.get("radius", 1.0)), ""))
    if "points" in s:
        for part, lst in s["points"].items():
            for x in lst:
                out.setdefault(part, []).append((x["id"], x["at"], float(x["radius"]), ""))
    if "d4" in s:
        d = json.loads((ROOT / s["d4"]).read_text())
        for k, x in d.items():
            if isinstance(x, dict) and "centre" in x:
                out.setdefault("all", []).append((f"{k} {x.get('name', '')}", x["centre"], 0.8, ""))
    return out


CAL_TAG = {"*": "v1", "eyes": "v2"}


def findings_for(npz, palette, checks, cfg, cache, cached_only=False):
    """all missing checks in ONE run (one load, one embree scene), cached per mesh + check; ranked together."""
    def cpath(c):
        # cache key = mesh + check + CAL_TAG (bump CAL_TAG or delete files when a check's code changes)
        key = hashlib.md5((str(npz) + c + CAL_TAG.get(c, CAL_TAG["*"])).encode()).hexdigest()[:10]
        return Path(cache) / f"{Path(npz).parent.name}_{Path(npz).stem}_{c}_{key}.json"
    missing = [c for c in checks if not cpath(c).exists()]
    if missing and cached_only:
        return None
    if missing:
        t0 = time.time()
        res = run(str(ROOT / npz), palette=palette, cfg=cfg, checks=missing, out=None, html=False,
                  log=lambda *a: print("   ", *a, flush=True))
        dt = (time.time() - t0) / len(missing)
        for c in missing:
            ch = res["checks"][c]
            d = dict(runtime=ch["runtime_s"], wall=dt,
                     check={kk: vv for kk, vv in ch.items() if kk != "metrics"} | {"metrics": _short(ch["metrics"])},
                     findings=[f.as_dict() for f in res["ranked"] if f.check == c])
            cpath(c).write_text(json.dumps(d, default=str))
        del res
    allf, info, rt = [], {}, 0.0
    for c in checks:
        d = json.loads(cpath(c).read_text())
        allf += d["findings"]; info[c] = d["check"]; rt += d.get("wall", d["runtime"])
    allf.sort(key=lambda f: (not f["fail"], -f["severity"]))
    return dict(npz=npz, runtime=rt, checks=info, findings=allf)


def _short(m):
    return {k: v for k, v in m.items() if k not in ("trace", "per_pair")}


def keep(f, flt):
    """threshold sweep filter on cached findings."""
    if not f["fail"]:
        return False
    c = f["check"]
    if c == "islands" and f["value"] < flt.get("island_min_mm2", 0):
        return False
    if c == "roughness" and f["value"] < flt.get("rough_thr", 0):
        return False
    if c == "thin" and f.get("extra", {}).get("mm2", 1) < flt.get("strand_min_mm2", 0):
        return False
    if c in ("sawtooth", "hidden") and f["value"] < flt.get("saw_min_mm2", 0):
        return False
    if c in flt.get("off", []):
        return False
    if flt.get("protect") and f.get("_prot") and c in ("islands", "thin", "roughness", "sawtooth", "hidden", "clay"):
        return False
    return True


_PROT = {}


def mark_protected(npz, findings, tol=0.12):
    """flag findings that sit on the job's designed-feature mask (npz 'protect'); cached per npz."""
    if npz not in _PROT:
        z = np.load(ROOT / npz, mmap_mode="r")
        if "protect" not in z.files:
            _PROT[npz] = None
        else:
            pr = np.asarray(z["protect"]).astype(bool)
            Fp = np.asarray(z["f"])[pr]
            V = np.asarray(z["v"], float)
            from scipy.spatial import cKDTree
            _PROT[npz] = cKDTree(V[Fp].mean(1)) if len(Fp) else None
    t = _PROT[npz]
    for f in findings:
        f["_prot"] = bool(t is not None and t.query(f["at"])[0] <= tol)


def evaluate(results, flt, radius_min=1.5):
    rows = []; fa = {}
    for r in results:
        F = [f for f in r["findings"] if keep(f, flt)]
        P = np.array([f["at"] for f in F]) if F else np.zeros((0, 3))
        S = spots(F, flt.get("spot_mm", 1.0), get=lambda f: (f["at"], f["check"], f["severity"], True))
        S = [x for x in S if len(x[2]) >= flt.get("min_checks", 1) and x[0] >= flt.get("min_score", 0)]
        spot_of = {}
        for k, (_, mem, _) in enumerate(S):
            for i in mem:
                spot_of[i] = k
        r["n_spots"] = len(S)
        r["spot_scores"] = [round(x[0], 2) for x in S[:20]]
        for cid, at, rad, note in r["circles"]:
            lim = max(radius_min, rad)
            d = np.linalg.norm(P - np.array(at), axis=1) if len(P) else np.zeros(0)
            hit = np.array([i for i in np.flatnonzero(d <= lim) if i in spot_of], int)
            checks = sorted(set(F[i]["check"] for i in hit))
            rank = int(hit.min()) + 1 if len(hit) else None
            srank = min(spot_of[i] for i in hit) + 1 if len(hit) else None
            rows.append(dict(set=r["set"], part=r["part"], id=cid, caught=bool(len(hit)), checks=checks, best_rank=rank,
                             spot_rank=srank, spot_score=round(S[srank - 1][0], 2) if srank else None,
                             n_near=int(len(hit))))
        if r["role"] in ("fixed", "accepted"):
            key = (r["figurine"], r["role"])
            fa.setdefault(key, []).append(len(F))
        r["kept"] = len(F)
    return rows, fa


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", default=str(Path.home() / "AppData/Local/Temp/qa_az_cal"))
    ap.add_argument("--checks", default="fast")
    ap.add_argument("--only"); ap.add_argument("--report"); ap.add_argument("--no-fixed", action="store_true")
    ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--cached-only", action="store_true", help="evaluate only meshes already in the cache (no runs)")
    a = ap.parse_args(argv)
    Path(a.cache).mkdir(parents=True, exist_ok=True)
    cfg = load_config()
    cfg["protect_mode"] = "off"          # the protect mask is a sweep variant here (mark_protected), not a demotion
    checks = FAST if a.checks == "fast" else (DEFAULT_ORDER if a.checks == "all" else a.checks.split(","))
    checks = [c for c in checks if c not in ("art", "decode3mf", "gcode", "regression")]
    fx = json.loads((Path(__file__).parent / "fixtures.json").read_text())
    results = []
    for s in fx["sets"]:
        if a.only and a.only not in s["name"]:
            continue
        circ = circles_of(s)
        for role in ("rejected", "fixed"):
            if role not in s or (role == "fixed" and a.no_fixed):
                continue
            for part, npz in s[role].items():
                print(f"[{s['name']}] {role} {part}: {npz}", flush=True)
                d = findings_for(npz, s["palette"], checks, cfg, a.cache, a.cached_only)
                if d is None:
                    continue
                mark_protected(npz, d["findings"])
                cs = circ.get(part, []) if role == "rejected" else []
                rr = "accepted" if (role == "fixed" and s.get("accepted")) else role
                results.append(dict(set=s["name"], figurine=s["figurine"], part=part, role=rr, npz=npz,
                                    circles=cs, findings=d["findings"], runtime=d["runtime"], checks=d["checks"],
                                    circles_fixed=circ.get(part, []) if role == "fixed" else []))
    variants = {"default": {}}
    if a.sweep:
        variants.update({
            "speck>=0.01": dict(island_min_mm2=0.01),
            "rough>=0.05": dict(rough_thr=0.05),
            "speck>=0.01 rough>=0.05 strand>=0.05 saw>=0.02": dict(island_min_mm2=0.01, rough_thr=0.05,
                                                                    strand_min_mm2=0.05, saw_min_mm2=0.02),
            "spots with >=2 checks": dict(min_checks=2),
            "spots >=2 checks, rough>=0.05": dict(min_checks=2, rough_thr=0.05),
            "spots >=3 checks": dict(min_checks=3),
            "spot score >= 6": dict(min_score=6),
            "spots >=2 checks, score >= 6": dict(min_checks=2, min_score=6),
            "protect mask silences designed faces": dict(protect=True),
            "protect + spots >=2 checks": dict(protect=True, min_checks=2),
            "protect + rough>=0.05": dict(protect=True, rough_thr=0.05),
            "protect + rough>=0.05 + speck>=0.01 + strand>=0.05": dict(protect=True, rough_thr=0.05,
                                                                         island_min_mm2=0.01, strand_min_mm2=0.05),
            "protect + rough>=0.05 + speck>=0.01 + strand>=0.05, spots >=2 checks": dict(
                protect=True, rough_thr=0.05, island_min_mm2=0.01, strand_min_mm2=0.05, min_checks=2),
            "no roughness": dict(off=["roughness"]),
            "no clay": dict(off=["clay"]),
            "islands + clay only": dict(off=["thin", "roughness", "eyes", "sawtooth", "hidden"]),
        })
    lines = ["# qa_az calibration on the owner's past circles", "",
             f"checks: {', '.join(checks)}; a circle is caught when a failing finding lies within max(1.5 mm, its "
             f"radius). False alarms = failing findings on an ACCEPTED round.", ""]
    summary = {}
    for vn, flt in variants.items():
        rows, fa = evaluate(results, flt)
        n = len(rows); c = sum(r["caught"] for r in rows)
        t5 = sum(1 for r in rows if r["spot_rank"] and r["spot_rank"] <= 5)
        t20 = sum(1 for r in rows if r["spot_rank"] and r["spot_rank"] <= 20)
        t50 = sum(1 for r in rows if r["spot_rank"] and r["spot_rank"] <= 50)
        acc = {k[0]: v for k, v in fa.items() if k[1] == "accepted"}
        acc_spots = {}
        for r in results:
            if r["role"] == "accepted":
                acc_spots.setdefault(r["figurine"], []).append(r.get("n_spots"))
        summary[vn] = dict(circles=n, caught=c, top5_spots=t5, top20_spots=t20, top50_spots=t50,
                           false_alarm_findings_accepted=acc, false_alarm_spots_accepted=acc_spots)
        lines.append(f"## variant: {vn}  ({json.dumps(flt)})")
        lines.append(f"recall {c}/{n} = {100 * c / max(n, 1):.0f} %; circle's spot in the top 5 of its mesh: {t5}; "
                     f"top 20: {t20}; top 50: {t50}; failing findings on ACCEPTED rounds: {json.dumps(acc)}; spots: "
                     f"{json.dumps(acc_spots)}")
        lines.append("")
        lines.append("| set | part | mesh role | circles | caught | findings kept | spots | runtime s |")
        lines.append("|---|---|---|---|---|---|---|---|")
        for r in results:
            rc = [x for x in rows if x["set"] == r["set"] and x["part"] == r["part"]] if r["role"] == "rejected" else []
            lines.append(f"| {r['set']} | {r['part']} | {r['role']} | {len(r['circles'])} | "
                         f"{sum(x['caught'] for x in rc) if rc else '-'} | {r.get('kept')} | {r.get('n_spots')} | {r['runtime']:.0f} |")
        # verdict simulation: the round FAILs when its best spot scores >= T
        lines += ["| spot score T | rejected meshes FAIL | fixed meshes FAIL | ACCEPTED meshes FAIL | circles in a spot >= T |",
                  "|---|---|---|---|---|"]
        for T in (2, 4, 6, 8, 10, 12, 15, 20, 25):
            def nf(role):
                rs = [r for r in results if r["role"] == role]
                return f"{sum(1 for r in rs if r.get('spot_scores') and r['spot_scores'][0] >= T)}/{len(rs)}"
            cin = sum(1 for x in rows if x["spot_score"] is not None and x["spot_score"] >= T)
            lines.append(f"| {T} | {nf('rejected')} | {nf('fixed')} | {nf('accepted')} | {cin}/{n} |")
        lines.append("")
        if vn == "default":
            lines += ["", "| circle | set | caught | by checks | finding rank | spot rank |", "|---|---|---|---|---|---|"]
            for x in rows:
                lines.append(f"| {x['id']} | {x['set']} {x['part']} | {'yes' if x['caught'] else 'NO'} | "
                             f"{','.join(x['checks'])} | {x['best_rank']} | {x['spot_rank']} |")
            # per check recall
            per = {}
            for x in rows:
                for cc in x["checks"]:
                    per[cc] = per.get(cc, 0) + 1
            lines += ["", f"circles caught per check (a circle can count for several): {json.dumps(per)}", ""]
            lines += ["", "| mesh | role | top spot scores |", "|---|---|---|"]
            for r in results:
                lines.append(f"| {r['set']} {r['part']} | {r['role']} | {r.get('spot_scores', [])[:6]} |")
            if a.report:
                Path(str(a.report) + ".json").write_text(json.dumps(dict(
                    rows=rows, meshes=[{k: r.get(k) for k in ("set", "figurine", "part", "role", "npz", "runtime",
                                                              "n_spots", "spot_scores", "kept")} for r in results]),
                    indent=1, default=str))
        lines.append("")
    txt = "\n".join(lines)
    print(txt)
    print(json.dumps(summary, indent=1))
    if a.report:
        Path(a.report).write_text(txt + "\n\n```\n" + json.dumps(summary, indent=1) + "\n```\n")


if __name__ == "__main__":
    main()
