"""clay_snap --dry --findings on every mesh, one at a time; > 6 min -> retry with --zone (circle bbox + 8 mm)."""
import json, subprocess, sys, time
from pathlib import Path
import numpy as np, psutil
sys.path.insert(0, str(Path(__file__).parent))
from meshes import ROOT, OUT, registry
from run_all import slug, absn, wait_ram

PY = "C:/Users/tejas/.venvs/e3d/Scripts/python.exe"
meshes, circles = registry()
order = sorted(meshes, key=lambda p: (0 if "before" in meshes[p]["roles"] else 1))
for p in order:
    od = OUT / "runs" / "clay_snap" / slug(p); od.mkdir(parents=True, exist_ok=True)
    if (od / "result.json").exists():
        continue
    if not wait_ram():
        print("RAM<3GB skip", p, flush=True); continue
    fj = od / "findings.json"
    cmd = [PY, str(ROOT / "scripts/auto/clay_snap.py"), absn(p), "-", "--dry", "--no-protect", "--findings", str(fj)]
    res = dict(mesh=p, cmd=cmd)
    t0 = time.time()
    print("run", p, flush=True)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=360)
        res["rc"] = r.returncode; (od / "stdout.log").write_text(r.stdout + r.stderr)
    except subprocess.TimeoutExpired:
        res["rc"] = "timeout>360s"
        sets = meshes[p]["sets"]
        pts = np.array([c["at"] for c in circles if c["set"] in sets and (c["before"] == p or c["after"] == p)], float)
        if len(pts):
            lo, hi = pts.min(0) - 8, pts.max(0) + 8
            zone = f"{lo[0]:.2f},{hi[0]:.2f},{lo[1]:.2f},{hi[1]:.2f},{lo[2]:.2f},{hi[2]:.2f}"
            cmd = cmd + ["--zone", zone]; res["zone"] = zone; res["cmd"] = cmd
            wait_ram(); t0 = time.time()
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=360)
                res["rc"] = r.returncode; (od / "stdout.log").write_text(r.stdout + r.stderr)
            except subprocess.TimeoutExpired:
                res["rc"] = "timeout>360s with zone"
    res["runtime_s"] = round(time.time() - t0, 1)
    try:
        j = json.loads(fj.read_text())
        res["findings"] = j if isinstance(j, list) else j.get("findings", j)
        res["ok"] = True
    except Exception as e:
        res["ok"] = False; res["error"] = repr(e)
        lg = od / "stdout.log"
        res["tail"] = lg.read_text(errors="replace")[-1500:] if lg.exists() else ""
    (od / "result.json").write_text(json.dumps(res, default=str))
    print(" rc", res["rc"], res["runtime_s"], "ok", res["ok"], len(res.get("findings", []) or []), flush=True)
