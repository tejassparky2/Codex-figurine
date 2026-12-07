#!/usr/bin/env python3
"""One driver for a job spec (JOB.yaml): write it, validate it, plan before colouring, gate before sending.

    python scripts/fig.py init projects/<job> --product figure_group --style pixar [--height 150]
    python scripts/fig.py validate projects/<job>/JOB.yaml
    python scripts/fig.py plan projects/<job>/JOB.yaml model.3mf [more part files] [-o PLAN.md]
    python scripts/fig.py gate projects/<job>/JOB.yaml Part-A.3mf Part-B.3mf [--npz a.npz b.npz] [--slice]

validate  spec errors (unknown style, a spool not on the shelf, a colour not in the palette, brown irises, lipstick,
          two-tone hair) and warnings for the owner (more colours than heads on one person, faces too small).
plan      FEASIBILITY BEFORE COLOURING, on a rough or finished painted 3MF: colours per file against the heads,
          the pause plan at the print tilt and upright (scripts/pause_plan.py), and every designed feature size
          that follows from the measured eye openings against the nozzle.  Writes PLAN.md for the owner (Review 0).
gate      everything that must pass before a file goes to the owner, in one exit code: circle fixtures
          (circles.py check), objects (object_score.py check), read-back against the working .npz, and
          print_gate.py (--slice adds the G-code check).  A missing circles.json / objects.json is reported, not
          skipped silently.
soles / parts / base / export   the shared builders in scripts/kit.py with the same arguments: flat-sole plane
          cut, per-person parts with glue membranes (fails on extra bodies / slivers), base + plaque, and the per-part
          U1 files with the pause plan at the tilt or upright.
Design: docs/WORKFLOW_V2.md.  Rules as numbers: pipeline/rules.py.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# autocheck findings that fail the gate: colour that crossed onto another object (contact), a stray piece of one
# colour inside another (island), a strand.  Jaggy edges are reported, not failed (not calibrated yet).
# JOB.yaml checks.autocheck_fail_mm2 overrides the area.
AUTOCHECK_FAIL_KINDS = ("island", "contact", "strand")
AUTOCHECK_FAIL_MM2 = 0.5      # couple r1 (owner circled it): 40 findings >= 0.5 mm2 (38 strands, 2 islands) of 938
sys.path.insert(0, str(HERE.parent))
from pipeline import job as JB  # noqa: E402
from pipeline import rules as R  # noqa: E402

PY = sys.executable
KIT = {"soles": "soles", "parts": "split", "base": "base", "export": "export"}


def run(*args):
    r = subprocess.run([PY, *map(str, args)], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def cmd_init(a):
    d = Path(a.job_dir)
    p = d / "JOB.yaml"
    if p.exists():
        raise SystemExit(f"{p} exists; edit it instead")
    d.mkdir(parents=True, exist_ok=True)
    p.write_text(JB.template(d.name, a.product, a.style, a.height), encoding="utf-8")
    print(f"wrote {p}: fill in the palette, the people and their objects, then `fig.py validate`")
    return 0


def cmd_measure(a):
    sys.path.insert(0, str(HERE))
    import intake
    return intake.main([a.glb, a.out_dir, "--job", a.job, *a.rest])


def cmd_validate(a):
    d = JB.load(a.job)
    err, warn = JB.validate(d)
    der, w2 = JB.derive(d)
    for e in err:
        print("ERROR  ", e)
    for w in warn + w2:
        print("WARNING", w)
    for pid, e in der["eyes"].items():
        print(f"eyes {pid}: opening {e['opening_mm']} mm -> iris r {e['iris_radius_mm']} mm, lash {e['lash_mm']} mm"
              + (f", catchlight r {e['catchlight_radius_mm']} mm" if e.get("catchlight_radius_mm") else ", no catchlight"))
    print(f"{len(err)} error(s), {len(warn) + len(w2)} warning(s)")
    return 1 if err else 0


def cmd_plan(a):
    d = JB.load(a.job)
    err, warn = JB.validate(d)
    der, w2 = JB.derive(d)
    pr = d.get("printer") or {}
    heads = int(pr.get("heads", R.HEADS))
    tilt = float(pr.get("tilt_deg", R.TILT_DEG))
    lines = [f"# Plan before colouring: {d.get('job')}", "",
             f"Style {d.get('style')}, {d.get('height_mm')} mm, {heads} heads, default tilt {tilt} deg.", ""]
    if err:
        lines += ["## Spec errors (fix first)"] + [f"- {e}" for e in err] + [""]
    lines += ["## Things the owner should know before colouring"] + [f"- {w}" for w in warn + w2] + [""]
    if der["eyes"]:
        lines += ["## Designed eye sizes (from the measured openings and docs/RULES.md 4.9 / 4.10)",
                  "| Person | Opening mm | Iris r mm | Catchlight r mm | Lash mm |", "|---|---|---|---|---|"]
        lines += [f"| {p} | {e['opening_mm']} | {e['iris_radius_mm']} | {e.get('catchlight_radius_mm') or '-'} | "
                  f"{e['lash_mm']} |" for p, e in der["eyes"].items()] + [""]
    worst = 0
    lines += ["## Heads and pauses per file", "| File | Colours | Tilted | Upright | Verdict |", "|---|---|---|---|---|"]
    detail = []
    with tempfile.TemporaryDirectory() as t:
        for m in a.models:
            res = {}
            for label, ang in (("tilt", tilt), ("upright", 0.0)):
                out = Path(t) / f"{Path(m).stem}_{label}.json"
                rc, txt = run(HERE / "pause_plan.py", m, "--tilt-x", ang, "--heads", heads, "--margin",
                              R.COUNT_MARGIN_MM, "--min-gap", R.PAUSE_GAP_TARGET_MM, "-o", out)
                res[label] = (json.loads(out.read_text()) if out.is_file() else {"feasible": None}, txt)
            jt, ju = res["tilt"][0], res["upright"][0]
            ncol = len(jt.get("slots", {})) or len(ju.get("slots", {}))

            def word(j):
                if j.get("feasible") is None:
                    return "could not plan"
                return "plan exists" if j["feasible"] else f"NO plan ({j.get('max_colours_at_one_height')} colours at one height)"
            if jt.get("feasible"):
                verdict = f"print tilted {tilt} deg"
            elif ju.get("feasible"):
                verdict = "print UPRIGHT (no plan at the tilt; RULES 5.2), supports blocked on faces"
            else:
                verdict = "SPLIT or MERGE needed: no plan in either orientation (RULES 4.1 order)"
                worst = 1
            lines.append(f"| {Path(m).name} | {ncol} | {word(jt)} | {word(ju)} | {verdict} |")
            pick = "tilt" if jt.get("feasible") or not ju.get("feasible") else "upright"
            detail += [f"### {Path(m).name} ({pick})", "```", res[pick][1][-3000:], "```", ""]
    lines += [""] + detail
    out = Path(a.out) if a.out else Path(d["_path"]).with_name("PLAN.md")
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:len(lines) - len(detail)]))
    print(f"wrote {out}")
    return 1 if (err or worst) else 0


def matches_autocheck_declaration(finding, region):
    """Match intentionally visible projected paint without exempting other defects."""
    return (
        finding["kind"] in region.get("kinds", ["island"])
        and ("from" not in region or finding.get("from") == region["from"])
        and ("to" not in region or finding.get("to") == region["to"])
        and finding["area_mm2"] <= region.get("area_max_mm2", float("inf"))
        and "at" in region
        and sum((p - q) ** 2 for p, q in zip(finding["at"], region["at"])) ** 0.5 <= float(region["radius"])
    )


def cmd_gate(a):
    """Every check is a separate process and none needs another's result, so they run side by side
    (owner 2026-12-05: "use both cpu and gpu efficiency to speed up"; RULES 8.6).  --jobs N (default 3: 16 GB RAM
    holds two 3 M-face autochecks + an Orca slice); --jobs 1 = the old one-after-another run.  Results are listed
    in the same fixed order whatever finishes first, and each check prints its own wall time."""
    import time
    from concurrent.futures import ThreadPoolExecutor
    d = JB.load(a.job)
    root = Path(d["_path"]).parent
    files = d.get("files") or {}
    err, _ = JB.validate(d)
    tasks = []                       # (name, fn -> list of (check, pass, note)); fn may print FAIL lines

    def timed(name, fn):
        def go():
            t = time.time()
            out = fn()
            dt = time.time() - t
            print(f"  [{dt:7.1f} s] {name}", flush=True)
            return out
        return go

    for key, tool in (("circles", "circles.py"), ("objects", "object_score.py")):
        f = root / files.get(key, f"{key}.json")
        if not f.is_file():
            tasks.append((key, lambda f=f, key=key: [(key, False, f"{f.name} not found: no {key} were checked")]))
            continue

        def chk(key=key, tool=tool, f=f):
            flag = "--circles" if key == "circles" else "--objects"
            rc, txt = run(HERE / tool, "check", *a.models, flag, f)
            if rc and not a.quiet:
                print("\n".join(ln for ln in txt.splitlines() if ln.startswith("FAIL"))[:4000])
            return [(key, rc == 0, txt.splitlines()[-1] if txt else "")]
        tasks.append((key, chk))
    if a.npz:
        if len(a.npz) != len(a.models):
            raise SystemExit("--npz needs one working file per model, in the same order")
        for m, z in zip(a.models, a.npz):
            def rb(m=m, z=z):
                rc, txt = run(HERE / "circles.py", "readback", m, "--npz", z)
                return [(f"readback {Path(m).name}", rc == 0, "paint == labels" if rc == 0 else txt[-200:])]
            tasks.append((f"readback {Path(m).name}", rb))
    else:
        tasks.append(("readback", lambda: [("readback", False, "not run: pass --npz with the working files")]))
    # the leak guard (owner 2026-12-03: "our auto check guard didn't run?"): autocheck.py on every part, six views.
    # It is part of the gate, so it cannot be forgotten; a missing --npz is a FAIL, not a skip.
    td_obj = tempfile.TemporaryDirectory()
    td = td_obj.name
    if a.npz:
        import kit
        import numpy as np
        fail_mm2 = float((d.get("checks") or {}).get("autocheck_fail_mm2", AUTOCHECK_FAIL_MM2))
        pal = Path(td) / "palette.json"
        pal.write_text(json.dumps({"palette": [hx for _, _, hx in kit._palette(d)]}))
        decl_f = getattr(a, "autocheck_declared", None) or (root / files.get("declared", "declared.json"))
        regs = json.loads(decl_f.read_text()).get("designed", []) if decl_f.is_file() else []
        for k_m, (m, zf) in enumerate(zip(a.models, a.npz)):
            def ac(m=m, zf=zf, k_m=k_m):
                rep = Path(m).with_name(Path(m).stem + "_autocheck.json")
                sheet = Path(m).with_name(Path(m).stem + "_autocheck")
                extra = []
                bad = None
                with np.load(zf) as zz:          # designed windows (drawn eyes, lashes, teeth crescent) saved with the
                    if "protect" in zz.files:    # working file as a bool per face: autocheck never flags them (2026-12-04)
                        pr = np.asarray(zz["protect"], bool).ravel()
                        if len(pr) != len(zz["f"]):
                            bad = f"protect has {len(pr)} entries for {len(zz['f'])} faces"
                        pp = Path(td) / (Path(zf).stem + f"_{k_m}_protect.npy")
                        np.save(pp, pr)
                        extra = ["--protect", pp]
                if bad:
                    return [(f"autocheck {Path(m).name}", False, "not run: " + bad)]
                # a report left by an earlier run must never stand in for this one (Dot audit 2026-12-04: a crashed
                # scan with an old clean report on disk gave GATE PASS). Exit 1 = findings left; a traceback = crash.
                rep.unlink(missing_ok=True)
                rc, txt = run(HERE / "autocheck.py", zf, "--palette", pal, "--report", rep, "--sheet", sheet,
                              "--kinds", "island,strand,jaggy,contact", *extra)
                if rc not in (0, 1) or "Traceback (most recent call last)" in txt or not rep.is_file():
                    return [(f"autocheck {Path(m).name}", False, f"crashed or no report (rc {rc}): " + txt[-200:])]
                try:
                    found = json.loads(rep.read_text())["rounds"][0]
                except (ValueError, KeyError, IndexError) as e:
                    return [(f"autocheck {Path(m).name}", False, f"report unreadable: {e!r}")]
                big = [f for f in found if f["kind"] in AUTOCHECK_FAIL_KINDS and f["area_mm2"] >= fail_mm2]
                # declared.json regions (same file print_gate reads): a finding inside one, of a kind it lists, was
                # measured on the mesh and is designed (teal bust 2026-12-04: a 4 mm jaw band seen edge-on reads as a
                # strand). Each entry must say what was measured ("_why"); entries without "kinds" cover islands only.
                dec = []
                for f in big:
                    for rg in regs:
                        if matches_autocheck_declaration(f, rg):
                            dec.append(rg.get("id", "designed"))
                            f["declared"] = rg.get("id", "designed")
                            break
                big = [f for f in big if "declared" not in f]
                by = {}
                for f in big:
                    by[f["kind"]] = by.get(f["kind"], 0) + 1
                return [(f"autocheck {Path(m).name}", not big,
                         f"{len(found)} findings, {len(big)} leaks >= {fail_mm2} mm2 {by or ''}"
                         + (f", {len(dec)} declared ({', '.join(sorted(set(dec)))})" if dec else "")
                         + f"; marked views in {sheet.name}/")]
            tasks.append((f"autocheck {Path(m).name}", ac))

            # whole-head hair-edge check (owner couple r7 2026-12-05: "Hairs looks jagged"): WARN only for now
            def he(m=m, zf=zf):
                hrep = Path(m).with_name(Path(m).stem + "_hair_edge.json")
                hsheet = Path(m).with_name(Path(m).stem + "_hair_edge")
                hrep.unlink(missing_ok=True)
                rc, txt = run(HERE / "hair_edge_score.py", zf, "--job", a.job,
                              "--report", hrep, "--sheet", hsheet)
                last = txt.splitlines()[-1] if txt else ""
                if rc == 0 and hrep.is_file():
                    return [(f"hair_edge {Path(m).name}", True, f"{last}; marked views in {hsheet.name}/", False)]
                if rc == 1 and hrep.is_file():
                    return [(f"hair_edge {Path(m).name}", True, f"{last}; marked views in {hsheet.name}/", True)]
                return [(f"hair_edge {Path(m).name}", True, f"check error (rc {rc}): {txt[-180:]}", True)]
            tasks.append((f"hair_edge {Path(m).name}", he))
    else:
        tasks.append(("autocheck", lambda: [("autocheck", False, "not run: pass --npz with the working files")]))
    tilt = float((d.get("printer") or {}).get("tilt_deg", R.TILT_DEG))
    for m in a.models:
        def pg(m=m):
            sidecar = Path(str(m) + ".placement.json")
            planned = json.loads(sidecar.read_text()).get("tilt_x", tilt) if sidecar.is_file() else tilt
            args = [HERE / "print_gate.py", m, "--tilt-x", a.tilt if a.tilt is not None else planned]
            if a.slice:
                args.append("--slice")
            decl = root / files.get("declared", "declared.json")      # designed islands (a watch, buttons): same file as export
            if decl.is_file():
                args += ["--declared", decl]
            rc, txt = run(*args)
            return [(f"print_gate {Path(m).name}" + (" --slice" if a.slice else " (NOT sliced)"), rc == 0,
                     txt.splitlines()[-1][:120] if txt else "")]
        tasks.append((f"print_gate {Path(m).name}", pg))
    if getattr(a, "fragile", False):               # opt-in: thin features that snap at support removal or in shipping
        for m in a.models:
            def fg(m=m):
                fo = Path(m).with_name(Path(m).stem + "_fragile")
                args = [HERE / "fragile_gate.py", m, "-o", fo, "--tilt-x", a.tilt if a.tilt is not None else tilt]
                if a.slice:
                    args.append("--slice")
                rc, txt = run(*args)
                return [(f"fragile_gate {Path(m).name}" + (" --slice" if a.slice else " (NOT sliced)"), rc == 0,
                         txt.splitlines()[-1][:120] if txt else "")]
            tasks.append((f"fragile_gate {Path(m).name}", fg))
    # longest first (slices, then autochecks/hair_edge), so the pool never ends waiting on one late start
    def rank(n):
        return 0 if n.startswith(("print_gate", "fragile")) else 1 if n.startswith(("autocheck", "hair_edge")) else 2
    order = sorted(range(len(tasks)), key=lambda i: (rank(tasks[i][0]), i))
    jobs = max(1, int(getattr(a, "jobs", 3) or 3))
    t0 = time.time()
    outs = {}
    with ThreadPoolExecutor(max_workers=jobs) as ex:
        futs = {i: ex.submit(timed(tasks[i][0], tasks[i][1])) for i in order}
        for i, fu in futs.items():
            try:
                outs[i] = fu.result()
            except Exception as e:  # noqa: BLE001  a crashed check is a FAIL, never a skip
                outs[i] = [(tasks[i][0], False, f"crashed: {e!r}")]
    td_obj.cleanup()
    print(f"  checks: {len(tasks)} in {time.time() - t0:.1f} s wall, {jobs} at a time")
    results = [("spec", not err, f"{len(err)} error(s)")]
    for i in range(len(tasks)):
        results += outs[i]
    # a release needs the real slice (Dot audit 2026-12-04: the gate could PASS without slicing). A draft run without
    # --slice still prints every other check, but the verdict is FAIL.
    if not a.slice:
        results.append(("slice", False, "not sliced: a release gate needs --slice (Snapmaker Orca / OrcaSlicer CLI)"))
    ok = all(r[1] for r in results)
    for item in results:
        name, good, note = item[0], item[1], item[2]
        is_warn = bool(item[3]) if len(item) > 3 else False
        tag = "WARN" if is_warn else ("PASS" if good else "FAIL")
        print(f"{tag:<4s}  {name:<40s} {note}")
    print("\nGATE " + ("PASS" if ok else "FAIL: do not send"))
    if a.report:
        Path(a.report).write_text(json.dumps([
            {"check": it[0], "pass": it[1],
             "status": "WARN" if (len(it) > 3 and it[3]) else ("PASS" if it[1] else "FAIL"),
             "note": it[2]}
            for it in results
        ], indent=1), encoding="utf-8")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("job_dir"); p.add_argument("--product", default="figure", choices=R.PRODUCTS)
    p.add_argument("--style", default="pixar", choices=R.STYLES); p.add_argument("--height", type=float)
    p.set_defaults(fn=cmd_init)
    p = sub.add_parser("validate"); p.add_argument("job"); p.set_defaults(fn=cmd_validate)
    p = sub.add_parser("measure", help="intake + measure a Tripo GLB (scripts/intake.py); writes JOB.lock.yaml")
    p.add_argument("job"); p.add_argument("glb"); p.add_argument("out_dir")
    p.set_defaults(fn=cmd_measure)
    p = sub.add_parser("plan"); p.add_argument("job"); p.add_argument("models", nargs="+"); p.add_argument("-o", "--out")
    p.set_defaults(fn=cmd_plan)
    p = sub.add_parser("gate"); p.add_argument("job"); p.add_argument("models", nargs="+")
    p.add_argument("--npz", nargs="*"); p.add_argument("--slice", action="store_true"); p.add_argument("--tilt", type=float)
    p.add_argument("--report"); p.add_argument("--quiet", action="store_true")
    p.add_argument("--autocheck-declared", type=Path, help="use a reviewed projection declaration file for autocheck only")
    p.add_argument("--jobs", type=int, default=3, help="checks run side by side (default 3; 1 = one after another)")
    p.add_argument("--fragile", action="store_true", help="also run scripts/fragile_gate.py on every model (thin "
                   "features that break at support removal or in shipping); fix with scripts/fragile_fix.py")
    p.set_defaults(fn=cmd_gate)
    for name, kit in KIT.items():                    # the shared builders (scripts/kit.py), same arguments
        sub.add_parser(name, help=f"kit.py {kit}: see `python scripts/kit.py {kit} -h`", add_help=False)
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in KIT:
        sys.path.insert(0, str(HERE))
        import kit
        return kit.main([KIT[argv[0]], *argv[1:]])
    a, extra = ap.parse_known_args(argv)
    if extra and a.cmd != "measure":
        ap.error("unrecognized arguments: " + " ".join(extra))
    a.rest = extra
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
