"""Round 4 stage replay on archived paint and the shared b0 arm."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

import replay_colouring as R
from clothes_edge_cut import count_islands, design_lock
from edge_gallery import gallery
from fig import AUTOCHECK_FAIL_KINDS, AUTOCHECK_FAIL_MM2, matches_autocheck_declaration
from pipeline import boundary

REPO = R.REPO
F1 = REPO / "projects/couple_gown_sherwani/f1"
HOLDOUT = REPO / "codex-results/round3/holdout"
METADATA = REPO / "projects/replay_round3_restored_fresh/metadata"
ROLES = REPO / "docs/experiments/clothes_roles.json"
STAGES = {"crease": "clothes_edge_cut.py", "relief": "clothes_relief_cut.py", "gap": "clothes_border_gap.py"}


def wait_for_memory():
    subprocess.run([sys.executable, str(R.HERE / "f1/waitfor.py"), "--ram", "3"], check=True)


def run_stage(name, cmd, out, log):
    wait_for_memory()
    return R.run_tool([R.HERE / "bench.py", "--name", name, "--tsv", out / "times.tsv", "--",
                       sys.executable, *cmd], log)


def declarations(path):
    return R.read_json(path).get("designed", []) if path.is_file() else []


def leaks(report, declared):
    hits = R.read_json(report)["rounds"][0]
    return sum(f["kind"] in AUTOCHECK_FAIL_KINDS and f["area_mm2"] >= AUTOCHECK_FAIL_MM2
               and not any(matches_autocheck_declaration(f, r) for r in declared) for f in hits)


def compact_score(rows):
    return {(Path(row["file"]).stem, row["id"]): row["status"] for row in rows
            if row["kind"] != "todo" and row["status"] in ("PASS", "FAIL")}


def score_b0(files, destination, palette, fixtures):
    report = destination / "circles.json"
    rc = R.run_tool([R.HERE / "circles.py", "check", *files, "--palette", palette, "--circles", fixtures,
                     "--report", report], destination / "circles.log")
    if rc not in (0, 1) or not report.is_file():
        raise RuntimeError(f"circle scoring failed; see {destination / 'circles.log'}")
    return R.read_json(report)["rows"]


def inputs(case, projects):
    if case == "b0":
        prior = F1 / "round3_reviewed_b0"
        job = prior / "job"
        group = "couple_gown_sherwani"
        source = projects / group
        parts = ("bride", "groom")
        return {
            "group": group, "palette": source / "color/palette.json", "meta": job,
            "source": [prior / "repaired" / f"{part}.npz" for part in parts],
            "protect": [prior / "creased" / f"{part}.protect.npy" for part in parts],
            "autocheck": [prior / "export" / f"{group}-{part}-U1_autocheck.json" for part in parts],
            "raw": declarations(job / "declared.json"),
            "reviewed": declarations(job / "reviewed_declarations.json"),
            "fixtures": R.read_json(prior / "circles_npz.json")["rows"],
            "art": source / "approved/couple_v2.png",
            "parts": parts,
        }
    prior = HOLDOUT / case
    score = R.read_json(prior / "score.json")
    config = R.read_json(R.MANIFEST)[case]
    meta = METADATA / case
    parts = list(config["early"])
    return {
        "group": case, "palette": prior / "palette.json", "meta": meta, "config": config,
        "source": [prior / f"{part}.welded.npz" for part in parts],
        "protect": [prior / f"{part}.design-protect.npy" for part in parts],
        "autocheck": [prior / f"{part}.autocheck.json" for part in parts],
        "raw": declarations(meta / "declared.json"), "reviewed": declarations(meta / "declared.json"),
        "fixtures": score["circles"]["rows"], "objects": score["objects"],
        "art": projects / case / config["art"], "parts": parts,
    }


def part_metrics(before, report, protection):
    if "before" in report:
        return report["before"], report["after"]
    wait_for_memory()
    with np.load(before) as mesh:
        arrays = {k: mesh[k] for k in mesh.files}
    v, f, l = (arrays[k] for k in ("v", "f", "l"))
    mask = design_lock(arrays, np.load(protection) if protection.is_file() else None)
    counts = count_islands(boundary.Topo(v, f), l, mask)
    return counts, counts


def evaluate(args, case):
    case_dir = args.out / case
    case_dir.mkdir()
    data = inputs(case, args.projects)
    result = {"parts": {}, "status": "partial"}
    paths, changed = [], False
    gate_candidate = True
    name = args.stage
    for part, source, protection, before in zip(data["parts"], data["source"], data["protect"], data["autocheck"]):
        target = case_dir / f"{part}.npz"
        diag = case_dir / f"{part}.stage.json"
        command = [R.HERE / STAGES[name], source, target,
                   "--roles", ROLES, "--job", data["group"], "--report", diag]
        if protection.is_file():
            command += ["--protect", protection]
        if name == "crease":
            command += ["--band-mm", args.band_mm]
        if name == "relief" and args.guard_components:
            command += ["--guard-components"]
        if name == "relief" and args.trace_round:
            command += ["--trace-round"]
        if run_stage(f"{case}_{name}_{part}", command, args.out, case_dir / f"{part}.stage.log"):
            raise RuntimeError(f"{case} {part}: the garment stage failed")
        report = R.read_json(diag)
        was_changed = bool(report.get("changed_faces") or report.get("cut_faces"))
        changed |= was_changed
        paths.append(target)
        first, second = part_metrics(source, report, protection)
        counts = {"raw_before": leaks(before, data["raw"]), "reviewed_before": leaks(before, data["reviewed"])}
        if was_changed and not args.quick:
            after = case_dir / f"{part}.autocheck.json"
            command = [R.HERE / "autocheck.py", target, "--palette", data["palette"],
                       "--report", after, "--kinds", "island,strand,jaggy,contact"]
            with np.load(target) as mesh:
                if "protect" in mesh:
                    mask_path = case_dir / f"{part}.autocheck-protect.npy"
                    np.save(mask_path, mesh["protect"])
                    command += ["--protect", mask_path]
            code = run_stage(f"{case}_scan_{part}", command, args.out, case_dir / f"{part}.autocheck.log")
            if code not in (0, 1) or not after.is_file():
                raise RuntimeError(f"{case} {part}: autocheck failed")
        else:
            after = None if was_changed else before
        if after:
            counts.update(raw_after=leaks(after, data["raw"]), reviewed_after=leaks(after, data["reviewed"]))
        weld_defects = sum(v for audit in report.get("weld", {}).values() for v in audit.values())
        gate_candidate &= (first["unprotected"] >= second["unprotected"]
                           and first["crumbs"] >= second["crumbs"]
                           and weld_defects == 0
                           and "raw_after" in counts
                           and counts["raw_after"] <= counts["raw_before"]
                           and counts["reviewed_after"] <= counts["reviewed_before"])
        result["parts"][part] = {"diagnostics": report, "islands_before": first, "islands_after": second, "leaks": counts}
        R.write_json(case_dir / "summary.json", result)

    wait_for_memory()
    if case == "b0":
        rows = score_b0(paths, case_dir, data["palette"], data["meta"] / "circles.json")
    else:
        from types import SimpleNamespace
        config = {**data["config"], "early": {part: {"mesh": str(path)} for part, path in zip(data["parts"], paths)}}
        scored = R.score(args.projects / case, data["meta"], config, case_dir,
                         SimpleNamespace(stage="early", method=None, autocheck=False, gate=False, render=False))
        rows = scored["circles"]["rows"]
        result["objects"] = scored["objects"]
        old_objects = data["objects"]
        gate_candidate &= result["objects"].get("failed", 0) <= old_objects.get("failed", 0)
    # Replay summaries use simple part names, while circles.py accepts whole filenames.
    old_status = compact_score(data["fixtures"])
    new_status = compact_score(rows)
    if old_status.keys() != new_status.keys():
        raise ValueError(f"{case}: fixture identity changed")
    result["before_pass"] = sum(v == "PASS" for v in old_status.values())
    result["after_pass"] = sum(v == "PASS" for v in new_status.values())
    result["scored"] = len(old_status)
    result["todo"] = sum(row["kind"] == "todo" for row in rows)
    result["regressed"] = [k for k in old_status if old_status[k] == "PASS" and new_status[k] != "PASS"]
    result["fixed"] = [k for k in old_status if old_status[k] != "PASS" and new_status[k] == "PASS"]
    result["status"] = "quick" if args.quick else "scored"
    result["stage_candidate"] = bool(gate_candidate and not result["regressed"] and not args.quick)
    R.write_json(case_dir / "summary.json", result)
    if args.render and changed:
        wait_for_memory()
        result["coverage"] = gallery(data["source"], paths, data["palette"], data["art"], case_dir / "review")
        R.write_json(case_dir / "summary.json", result)
    print(case, result["before_pass"], "->", result["after_pass"], "losses", result["regressed"], flush=True)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--projects", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--stage", choices=STAGES, required=True)
    p.add_argument("--jobs", nargs="+", default=["b0", *R.read_json(R.MANIFEST)])
    p.add_argument("--band-mm", type=float, default=1.2)
    p.add_argument("--guard-components", action="store_true")
    p.add_argument("--trace-round", action="store_true")
    p.add_argument("--quick", action="store_true")
    p.add_argument("--render", action="store_true")
    a = p.parse_args()
    a.projects, a.out = a.projects.resolve(), a.out.resolve()
    if not a.out.is_relative_to(REPO) or a.out.is_relative_to(a.projects):
        p.error("output must stay inside the worktree")
    a.out.mkdir(parents=True, exist_ok=False)
    result = {}
    for case in a.jobs:
        result[case] = evaluate(a, case)
        R.write_json(a.out / "summary.json", result)


if __name__ == "__main__":
    main()
