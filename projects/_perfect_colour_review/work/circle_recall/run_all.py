"""Run the 3 existing checkers on every mesh, ONE at a time (RAM >= 3 GB before each). Resumable.
usage: python run_all.py [checker,...] [before|all]"""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).parent))
from meshes import ROOT, OUT, JOBY, QPAL, registry  # noqa: E402

PY = "C:/Users/tejas/.venvs/e3d/Scripts/python.exe"
OLD_CACHE = Path.home() / "AppData/Local/Temp/qa_az_cal"
QCHECKS = ["islands", "thin", "roughness", "eyes", "sawtooth", "hidden", "clay"]
CAL_TAG = {"*": "v1", "eyes": "v2"}
LOG = OUT / "run_log.jsonl"


def slug(p):
    return hashlib.md5(p.encode()).hexdigest()[:8] + "_" + Path(p).parent.name + "_" + Path(p).stem


def wait_ram(gb=3.0):
    t0 = time.time()
    while psutil.virtual_memory().available / 2**30 < gb:
        if time.time() - t0 > 900:
            return False
        time.sleep(10)
    return True


def absn(p):
    return p if p.startswith("C:") else str(ROOT / p)


def old_qa_cache(p):
    """reuse the 2026-12-14 calibration cache (same code, same 7 checks) when complete; read-only."""
    files = []
    for c in QCHECKS:
        key = hashlib.md5((p + c + CAL_TAG.get(c, CAL_TAG["*"])).encode()).hexdigest()[:10]
        f = OLD_CACHE / f"{Path(p).parent.name}_{Path(p).stem}_{c}_{key}.json"
        if not f.exists():
            return None
        files.append(f)
    allf, rt = [], 0.0
    for f in files:
        d = json.loads(f.read_text())
        allf += d["findings"]; rt += d.get("wall", d["runtime"])
    return dict(findings=allf, runtime_s=rt, source="old calibration cache " + str(OLD_CACHE))


def cmd_for(checker, p, job, od):
    m = absn(p)
    if checker == "qa_az":
        return [PY, str(ROOT / "scripts/qa_az.py"), m, str(od), "--palette", QPAL[job], "--checks", ",".join(QCHECKS),
                "--no-html"]
    if checker == "wrong_colour":
        c = [PY, str(ROOT / "scripts/qa/wrong_colour.py"), m, str(od), "--no-sheet"]
        return c + (["--job", str(ROOT / JOBY[job])] if job in JOBY else ["--palette", QPAL[job]])
    if checker == "hair_edge":
        c = [PY, str(ROOT / "scripts/hair_edge_score.py"), m, "--report", str(od / "hair_edge.json"), "--no-render"]
        if job in JOBY:
            return c + ["--job", str(ROOT / JOBY[job])]
        d = json.loads(Path(QPAL[job]).read_text())
        return c + ["--palette", ",".join(d["hexes"]), "--names", ",".join(d["names"])]


def main():
    checkers = sys.argv[1].split(",") if len(sys.argv) > 1 else ["qa_az", "wrong_colour", "hair_edge"]
    scope = sys.argv[2] if len(sys.argv) > 2 else "all"
    meshes, _ = registry()
    order = sorted(meshes, key=lambda p: (0 if "before" in meshes[p]["roles"] else 1))
    if scope == "before":
        order = [p for p in order if "before" in meshes[p]["roles"]]
    for p in order:
        job = meshes[p]["job"]
        for ck in checkers:
            od = OUT / "runs" / ck / slug(p)
            done = od / "result.json"
            if done.exists():
                continue
            od.mkdir(parents=True, exist_ok=True)
            if ck == "qa_az":
                c = old_qa_cache(p)
                if c:
                    done.write_text(json.dumps(dict(mesh=p, checker=ck, ok=True, **c)))
                    print("cached", ck, p, flush=True)
                    continue
            if not wait_ram():
                print("RAM < 3 GB for 15 min, skip", ck, p, flush=True)
                continue
            cmd = cmd_for(ck, p, job, od)
            t0 = time.time()
            print("run", ck, p, flush=True)
            with open(od / "stdout.log", "w") as lg:
                try:
                    r = subprocess.run(cmd, stdout=lg, stderr=subprocess.STDOUT, cwd=str(ROOT), timeout=1200)
                    rc = r.returncode
                except subprocess.TimeoutExpired:
                    rc = "timeout"
            dt = time.time() - t0
            res = dict(mesh=p, checker=ck, cmd=cmd, rc=rc, wall_s=round(dt, 1), ram_free_gb_after=round(
                psutil.virtual_memory().available / 2**30, 2))
            try:
                if ck == "qa_az":
                    j = json.loads((od / "qa.json").read_text()); res["findings"] = j["findings"]
                elif ck == "wrong_colour":
                    j = json.loads((od / "wrong_colour.json").read_text()); res["findings"] = j["findings"]
                    res["summary"] = j.get("summary")
                else:
                    j = json.loads((od / "hair_edge.json").read_text())
                    res["findings"] = [dict(s, head=pid) for mr in j["models"] for pid, h in mr["heads"].items()
                                       for s in h.get("spots", [])]
                    res["heads"] = {pid: dict(status=h.get("status"), summary=h.get("summary"))
                                    for mr in j["models"] for pid, h in mr["heads"].items()}
                res["ok"] = True
                res["runtime_s"] = round(dt, 1)
            except Exception as e:  # noqa: BLE001
                res["ok"] = False; res["error"] = repr(e)
                res["tail"] = (od / "stdout.log").read_text(errors="replace")[-1500:]
            done.write_text(json.dumps(res, default=str))
            with open(LOG, "a") as f:
                f.write(json.dumps({k: v for k, v in res.items() if k not in ("findings",)}, default=str) + "\n")
            print(" ", ck, "rc", rc, f"{dt:.0f}s", "ok", res["ok"], len(res.get("findings", [])), flush=True)


if __name__ == "__main__":
    main()
