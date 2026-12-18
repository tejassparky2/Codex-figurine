"""glue_ready.py PART.npz ... --names a,b,c --out DIR [--printed a,b] : make every glue joint of a SPLIT model go together by hand, NO sanding.
Owner 2026-12-18: "on splits models ... glues and fit perfectly without any sanding ... the family of 6 glued correctly ... make sure it glues perfectly
without sanding or anything only for split models".

All parts in the SAME working frame (before any per-part tilt), as for glue_fit.py.  For every pair that shares a glue joint:
  1. joint_path.py  : is there a way in?  (grid test, every direction)
  2. if not         : joint_relief.py cuts the hooks off the part that MOVES (exact boolean, along its best way in, + 0.2 mm glue room)
                      the moving part = the one not printed yet (--printed names the parts already printed or printing: they never change)
  3. joint_exact.py : exact boolean test along that way in, with 0.1 mm of print error to the sides
  4. joint_path.py again
Writes DIR/NAME.npz for every part (changed or copied) + DIR/glue_ready.json; exit 0 only when every joint passes 3 and 4 and glue_fit
finds no overlap.  Then build the READY files from DIR/*.npz and run ready_checks.py --glue-with on each.
Why: family of 4 (2026-12-18) passed glue_fit at rest but had 0.2-0.3 mm hooks on all 3 joints and 0 free ways in; the family of 6
(glued smoothly) has 31-102 free ways in per joint.  Proven on the couple bust (hooks 0.87-1.38 mm -> exact PASS) and the family of 4."""
import argparse, json, re, shutil, subprocess, sys, time
from pathlib import Path
PY, Q = sys.executable, Path(__file__).resolve().parent


def run(*c):
    r = subprocess.run([str(x) for x in c], capture_output=True, text=True, encoding="utf-8", errors="replace"); return r.returncode, r.stdout + r.stderr


def path(a, b, out):
    rc, t = run(PY, Q / "joint_path.py", a, b, "--out", out); j = json.load(open(str(out) + ".json")) if Path(str(out) + ".json").is_file() else {}
    return rc == 0, j, t


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("parts", nargs="+"); ap.add_argument("--names", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--printed", default="", help="names of parts already printed / printing: never cut"); ap.add_argument("--rounds", type=int, default=2); a = ap.parse_args()
    t0 = time.time(); N = a.names.split(","); assert len(N) == len(a.parts); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); fixed = set(filter(None, a.printed.split(",")))
    cur = {n: out / f"{n}.npz" for n in N}
    for n, p in zip(N, a.parts):
        if Path(p).resolve() != cur[n].resolve(): shutil.copy(p, cur[n])
    rc, t = run(PY, Q / "glue_fit.py", *cur.values(), "--pairs", "--names", a.names, "--clearance", .4, "--json", out / "glue_fit0.json")
    g = json.load(open(out / "glue_fit0.json")); pairs = [k.split("|") for k, v in g.items() if "|" in k and isinstance(v, dict) and v.get("joint") != "no joint"]
    print("joints:", ", ".join("|".join(p) for p in pairs) or "none", flush=True); rep = {"joints": {}, "printed": sorted(fixed)}
    for x, y in pairs:
        if x in fixed and y in fixed: print(f"!! {x}|{y}: both printed, nothing can be cut"); rep["joints"][f"{x}|{y}"] = {"result": "FAIL", "why": "both printed"}; continue
        A, B = (x, y) if y not in fixed else (y, x)                    # B moves (and is cut); A stays
        r = {"fixed": A, "moves": B, "steps": []}; tag = out / f"jp_{A}_{B}"
        for k in range(a.rounds + 1):
            ok, j, txt = path(cur[A], cur[B], f"{tag}_{k}"); d = j.get("elev_az"); st = {"path": "PASS" if ok else "FAIL", "free": j.get("free"), "worst": j.get("worst"), "must_go_mm2": j.get("must_go_mm2"), "dir": d}
            if ok and d:
                rc, tx = run(PY, Q / "joint_exact.py", cur[A], cur[B], "--dir=%g,%g" % tuple(d)); st["exact"] = "PASS" if rc == 0 else "FAIL"; st["exact_log"] = tx.strip().splitlines()[-2:]
            r["steps"].append(st); print(f"{A}|{B} ({B} moves) round {k}: path {st['path']} free {st['free']} worst {st['worst']} exact {st.get('exact', '-')}", flush=True)
            if st["path"] == "PASS" and st.get("exact") == "PASS": break
            if k == a.rounds or not d: break
            new = out / f"{B}_r{k}.npz"; rc, tx = run(PY, Q / "joint_relief.py", cur[A], cur[B], new, "--dir=%g,%g" % tuple(d))
            print("   cut", B, "along", d, "|", " | ".join(l for l in tx.splitlines() if l.startswith(("off ", "new glue"))), flush=True)
            if rc != 0 or not new.is_file(): print(tx[-800:]); break
            shutil.copy(new, cur[B])
        r["result"] = "PASS" if r["steps"][-1]["path"] == "PASS" and r["steps"][-1].get("exact") == "PASS" else "FAIL"; rep["joints"][f"{A}|{B}"] = r
    rc, t = run(PY, Q / "glue_fit.py", *cur.values(), "--pairs", "--names", a.names, "--clearance", .4, "--json", out / "glue_fit.json"); g = json.load(open(out / "glue_fit.json"))
    ov = {k: v.get("overlap_mm3") for k, v in g.items() if "|" in k and isinstance(v, dict)}; rep["overlap_mm3"] = ov; bad_ov = [k for k, v in ov.items() if v and v > .5]
    bad = [k for k, v in rep["joints"].items() if v["result"] != "PASS"] + bad_ov; rep["result"] = "FAIL" if bad else "PASS"; json.dump(rep, open(out / "glue_ready.json", "w"), indent=1)
    print("overlap mm3:", ov); print(f"GLUE READY {rep['result']}" + (": " + ", ".join(bad) if bad else "") + f"  ({time.time() - t0:.0f} s)  parts -> {out}")
    return 1 if bad else 0


if __name__ == "__main__": sys.exit(main())
