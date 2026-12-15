"""hair_edge_score with --person (npz 'person' key -> npy) on the 2-person football meshes; recall on its circles."""
import json, subprocess, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from meshes import ROOT, OUT, registry

PY = "C:/Users/tejas/.venvs/e3d/Scripts/python.exe"
meshes, circles = registry()
res = {}
for p, m in meshes.items():
    if m["job"] != "football_dad_son":
        continue
    od = OUT / "runs" / "hair_edge_person" / Path(p).stem; od.mkdir(parents=True, exist_ok=True)
    z = np.load(ROOT / p, mmap_mode="r"); per = np.asarray(z["person"]); np.save(od / "person.npy", per)
    ids = sorted(int(x) for x in np.unique(per))
    cmd = [PY, str(ROOT / "scripts/hair_edge_score.py"), str(ROOT / p), "--job", str(ROOT / "projects/football_dad_son/JOB.yaml"),
           "--person", str(od / "person.npy"), "--report", str(od / "hair_edge.json"), "--no-render"]
    t0 = time.time(); r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT)); dt = time.time() - t0
    (od / "stdout.log").write_text(r.stdout + r.stderr)
    try:
        j = json.loads((od / "hair_edge.json").read_text())
        F = [s for mr in j["models"] for h in mr["heads"].values() for s in h.get("spots", [])]
        heads = [k for mr in j["models"] for k in mr["heads"]]
    except Exception as e:
        F, heads = [], repr(e)
    P = np.array([f["at"] for f in F], float).reshape(-1, 3)
    hits = []
    for c in circles:
        if c["before"] != p:
            continue
        d = np.linalg.norm(P - np.asarray(c["at"]), axis=1) if len(P) else np.zeros(0)
        hits.append(dict(id=c["id"], hit=bool((d <= max(c["radius"] or 0, 1.0)).any()),
                         near=round(float(d.min()), 2) if len(d) else None))
    res[p] = dict(cmd=cmd, rc=r.returncode, runtime_s=round(dt, 1), person_ids=ids, heads=heads, findings=len(F), circles=hits)
    print(p, r.returncode, round(dt, 1), heads, len(F), sum(h["hit"] for h in hits), "/", len(hits), flush=True)
(OUT / "hair_person.json").write_text(json.dumps(res, indent=1))
