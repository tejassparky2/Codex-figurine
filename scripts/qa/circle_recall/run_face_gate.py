"""face_gate.py on every mesh that carries a FACE circle (hairline, eye, brow, lash) as BEFORE or AFTER, then score.

usage: python scripts/qa/circle_recall/run_face_gate.py [run|score] [--out DIR]
  run    one mesh at a time (waits while free RAM < 3 GB), findings -> DIR/<slug>/findings.json (skips done meshes)
  score  recall on the face circles (HIT = a finding within max(radius, 1.0) mm + its spread; also printable-only),
         findings per BEFORE / AFTER mesh, circle still flagged on the AFTER mesh; compared with the old union and
         the clay-line check from results.json.  -> DIR/score.json
"""
import json
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from meshes import ROOT, QPAL, registry  # noqa: E402

PY = "C:/Users/tejas/.venvs/e3d/Scripts/python.exe"
FACE = ("hairline", "eye", "brow", "lash")


def slug(p):
    import hashlib
    return hashlib.md5(p.encode()).hexdigest()[:8] + "_" + Path(p).parent.name + "_" + Path(p).stem


def absn(p):
    return p if p.startswith("C:") else str(ROOT / p)


def palette(job):
    s = QPAL[job]
    if s.endswith(".json"):
        d = json.loads(Path(s).read_text())
        return ",".join(f"{n}={h}" for n, h in zip(d["names"], d["hexes"]))
    return s


def wait_ram(gb=3.0):
    import psutil
    t0 = time.time()
    while psutil.virtual_memory().available / 2 ** 30 < gb:
        if time.time() - t0 > 900:
            return False
        time.sleep(10)
    return True


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "run"
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else ROOT / "projects/_perfect_colour_review/work/circle_recall/runs/face_gate"
    meshes, circles = registry()
    fc = [c for c in circles if c["feature"] in FACE]
    todo = []
    for c in fc:
        for p in (c["before"], c["after"]):
            if p and p not in todo:
                todo.append(p)
    if mode == "run":
        for p in todo:
            od = out / slug(p); od.mkdir(parents=True, exist_ok=True)
            if (od / "findings.json").exists():
                continue
            wait_ram()
            cmd = [PY, str(ROOT / "scripts/qa/face_gate.py"), absn(p), "--palette", palette(meshes[p]["job"]), "--out", str(od / "findings.json")]
            t0 = time.time()
            r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT))
            (od / "stdout.log").write_text(r.stdout[-20000:] + r.stderr[-5000:])
            print(f"{p}: rc {r.returncode} {time.time() - t0:.0f} s; " + (r.stdout.strip().splitlines() or ["?"])[-1], flush=True)
        return 0
    old = json.loads((Path(__file__).parent / "results.json").read_text())
    oldc = {(r["set"], r["id"]): r for r in old["circles"]}
    clay = {(r["set"], r["id"]): r for r in old["clay_snap"]["circles"]}
    F = {}
    for p in todo:
        f = out / slug(p) / "findings.json"
        if f.exists():
            F[p] = json.loads(f.read_text())
    rows = []
    for c in fc:
        r = dict(set=c["set"], id=c["id"], job=c["job"], feature=c["feature"], before_mesh=c["before"], after_mesh=c["after"])
        lim = max(c["radius"] or 0, 1.0)
        for role in ("before", "after"):
            p = c[role]
            if not p or p not in F:
                r[role] = None; continue
            fs = F[p]["findings"]
            if not fs:
                r[role] = dict(any=False, printable=False, near_mm=None, types=[]); continue
            P_ = np.array([x["at"] for x in fs], float); sp = np.array([x.get("spread_mm", 0) for x in fs])
            d = np.linalg.norm(P_ - np.asarray(c["at"]), axis=1)
            hit = d <= lim + sp; pr = np.array([bool(x.get("printable")) for x in fs])
            r[role] = dict(any=bool(hit.any()), printable=bool((hit & pr).any()), near_mm=round(float(d.min()), 2),
                           types=sorted(set(fs[i]["type"] for i in np.flatnonzero(hit))))
        o = oldc.get((c["set"], c["id"]), {}); k = clay.get((c["set"], c["id"]), {})
        r["old_union"] = o.get("union"); r["old_union_plus_clay"] = k.get("new_union")
        rows.append(r)

    def tally(pred, g=None):
        out_ = defaultdict(lambda: [0, 0])
        for r in rows:
            v = pred(r)
            if v is None:
                continue
            k = r[g] if g else "all"; out_[k][1] += 1; out_[k][0] += int(v)
        return {k: f"{a}/{b}" for k, (a, b) in sorted(out_.items())}

    b_any = lambda r: None if r["before"] is None else r["before"]["any"]
    b_pr = lambda r: None if r["before"] is None else r["before"]["printable"]
    summ = dict(
        face_gate_any=dict(all=tally(b_any)["all"] if rows else "0/0", per_feature=tally(b_any, "feature"), per_job=tally(b_any, "job")),
        face_gate_printable=dict(all=tally(b_pr).get("all"), per_feature=tally(b_pr, "feature")),
        old_union=dict(all=tally(lambda r: r["old_union"]).get("all"), per_feature=tally(lambda r: r["old_union"], "feature")),
        old_union_plus_clay=dict(all=tally(lambda r: r["old_union_plus_clay"]).get("all"),
                                 per_feature=tally(lambda r: r["old_union_plus_clay"], "feature")),
        union_with_face_gate=dict(all=tally(lambda r: None if r["before"] is None else bool(r["old_union_plus_clay"] or r["before"]["any"])).get("all")),
        still_flagged_on_after_printable=tally(lambda r: None if (r["after"] is None or r["after_mesh"] == r["before_mesh"]) else r["after"]["printable"]).get("all"),
        still_flagged_on_after_any=tally(lambda r: None if (r["after"] is None or r["after_mesh"] == r["before_mesh"]) else r["after"]["any"]).get("all"),
    )
    per_mesh = {}
    for p, j in F.items():
        roles = sorted(meshes[p]["roles"])
        per_mesh[p] = dict(roles=roles, findings=len(j["findings"]), printable=j["printable"], verdict=j["verdict"],
                           types={t: sum(1 for x in j["findings"] if x["type"] == t and x.get("printable")) for t in
                                  ("hair_wall_rim", "eye_corner_wedge", "brow_tail")}, faces=len(j["faces"]), source=j.get("source"))
    res = dict(summary=summ, per_mesh=per_mesh, circles=rows)
    (out / "score.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(summ, indent=1))
    for p, m in per_mesh.items():
        print(f"  {m['verdict']} {m['printable']:3d}/{m['findings']:3d} {m['types']} {','.join(m['roles'])} {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
