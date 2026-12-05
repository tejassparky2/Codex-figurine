"""Replay the protected crease cut on the four early mesh archives."""
from __future__ import annotations

import argparse
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np

import replay_colouring as R
from art_replay import PPM, crops
import face_bench
from pipeline import intake, model, rules
from preview_sheets import label_strip, shade

JOB_KEYS = {"couple_gown_sherwani": "couple", "family_70th_birthday": "family_70th"}


def masks(vertices, triangles, frames, z_shift):
    """Reserve the front of each face from the brow line to below the mouth."""
    centre = vertices[triangles].mean(axis=1)
    locked = np.zeros(len(triangles), dtype=bool)
    for frame in frames.values():
        offset = centre - (frame["origin"] + [0, 0, z_shift])
        d = frame["interocular_mm"]
        u = offset @ frame["right"] / d
        v = offset @ frame["up"] / d
        front = offset @ frame["normal"] / d
        locked |= (np.abs(u) < 0.94) & (v > -0.86) & (v < 0.46) & (front > -0.39)
    return locked


def clean_part(path, target, frame_spec, height, z_shift, people, band, out, name):
    with np.load(path) as z:
        protect = masks(z["v"], z["f"], face_bench.load_reference_heads(frame_spec, height), z_shift)
    if not protect.any():
        raise ValueError(f"{name}: archived head protection did not intersect the mesh")
    mask = out / f"{name}.design-protect.npy"
    np.save(mask, protect)
    cmd = [R.HERE / "crease_cut.py", path, target, "--protect", mask, "--band-mm", band]
    if people:
        cmd.extend(["--person", people])
    log = out / f"{name}.method.log"
    if R.run_tool(cmd, log):
        raise RuntimeError(f"crease cutter failed. See {log}")


def gallery(first, second, palette, out):
    before = [model.load(p, palette) for p in first]
    after = [model.load(p, palette) for p in second]
    for a, b in zip(before, after):
        if not np.array_equal(a.F, b.F) or not np.array_equal(a.V, b.V):
            raise ValueError("crease trial must preserve geometry")
    offset = np.cumsum([0] + [len(m.V) for m in before[:-1]])
    v = np.concatenate([m.V for m in before])
    f = np.concatenate([m.F + o for m, o in zip(before, offset)])
    old, new = (np.concatenate([m.L for m in models]) for models in (before, after))
    changed = old != new
    rgb = np.stack([model.hex_rgb(h) for h in before[0].hexes])
    renderer = intake.Ortho(v, f, np.zeros_like(v, dtype=np.uint8))
    covered = np.zeros(len(f), dtype=bool)
    for yaw in R.YAWS:
        maps, _ = intake.world_view(renderer, v.min(0), v.max(0), yaw, PPM, ("clay", "ids"))
        ids = maps["ids"]
        visible = (ids >= 0) & changed[ids.clip(0)]
        covered[ids[visible]] = True
        painted_old, painted_new = shade(maps, rgb[old]), shade(maps, rgb[new])
        label_strip([maps["clay"], painted_old, painted_new],
                    [f"Grey sculpt {yaw:+d}", "Early paint", "Protected cut"]).save(out / f"overview_{yaw:+04d}.jpg")
        groups = cv2.dilate(visible.astype(np.uint8), np.ones((13, 13), np.uint8))
        _, _, stats, _ = cv2.connectedComponentsWithStats(groups, connectivity=8)
        patches = [{"box_xywh": row[:4].tolist()} for row in stats[1:]]
        crops(patches, (ids, None, maps["clay"], painted_old), (ids, None, maps["clay"], painted_new), out, yaw,
              names=("Grey sculpt", "Early paint", "Protected cut"))
    renderer.ctx.release()
    return {"changed": int(changed.sum()), "visible_changed": int(covered.sum())}


def run_job(a, name, config, baseline, frame_spec):
    out = a.out / name
    out.mkdir()
    metadata = a.baseline / "metadata" / name
    original, candidate = [], []
    people = frame_spec["early"].get("person") if name == "family_70th_birthday" else None
    fixture_transform = frame_spec.get("fixture_scale_from_150")
    height = frame_spec["height_mm"]
    shift = 0.
    if fixture_transform:
        height, shift = height * fixture_transform[0], fixture_transform[1]
    elif "job" in config:
        height = R.job.load(metadata / config["job"])["height_mm"]

    source_specs, weld_reports = {}, {}
    for part, spec in config["early"].items():
        path = a.baseline / name / f"{part}.input.npz"
        if not path.is_file():
            path = a.projects / name / spec["mesh"]
        target = out / f"{part}.candidate.npz"
        clean_part(path, target, frame_spec, height, shift, people, a.band_mm, out, part)
        if a.weld:
            safe = out / f"{part}.welded.npz"
            report_path = out / f"{part}.weld.json"
            command = [R.HERE / "weld_safe.py", target, safe, "--report", report_path, "--clusters"]
            code = R.run_tool(command, out / f"{part}.weld.log")
            weld_reports[part] = R.read_json(report_path) if report_path.is_file() else {"ok": False}
            if not code:
                target = safe
        original.append(path)
        candidate.append(target)
        source_specs[part] = {"mesh": str(target)}
    score_config = {**config, "early": source_specs}
    can_slice = all(r["ok"] for r in weld_reports.values())
    result = R.score(a.projects / name, metadata, score_config, out,
                     SimpleNamespace(stage="early", method=None, autocheck=a.autocheck, gate=a.gate and can_slice,
                                     gate_jobs=1, render=False))
    if a.gate and not can_slice:
        result["gate"] = {"status": "FAIL", "reason": "weld validation withheld printable output"}
    original_fixtures = {r["id"]: r["status"] for r in baseline["circles"]["rows"]}
    latest = {r["id"]: r["status"] for r in result["circles"]["rows"]}
    result["fixed"] = [key for key in latest if latest[key] == "PASS" and original_fixtures[key] != "PASS"]
    result["regressed"] = [key for key in latest if latest[key] != "PASS" and original_fixtures[key] == "PASS"]
    if weld_reports:
        result["weld"] = weld_reports
    if a.render:
        if a.weld:
            from edge_gallery import gallery as changed_geometry_gallery
            result["coverage"] = changed_geometry_gallery(
                original, candidate, out / "palette.json", a.projects / name / config["art"], out / "review")
        else:
            result["coverage"] = gallery(original, candidate, out / "palette.json", out)
    R.write_json(out / "score.json", result)
    print(name, "fixed", result["fixed"], "regressed", result["regressed"], flush=True)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--projects", type=Path, required=True)
    p.add_argument("--baseline", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--band-mm", type=float, default=rules.NOZZLE_MM)
    p.add_argument("--weld", action="store_true", help="audit final topology and score unsliced paint if repair withholds")
    p.add_argument("--gate", action="store_true", help="export and slice sequentially after a successful weld")
    p.add_argument("--autocheck", action="store_true")
    p.add_argument("--render", action="store_true")
    a = p.parse_args()
    a.projects, a.baseline, a.out = a.projects.resolve(), a.baseline.resolve(), a.out.resolve()
    if not a.out.is_relative_to(R.REPO) or a.out.is_relative_to(a.projects):
        p.error("--out must be inside this worktree and outside the input tree")
    a.out.mkdir(parents=True, exist_ok=False)
    combined = {}
    baseline = R.read_json(a.baseline / "summary.json")
    spec = face_bench.job_specs(a.projects)
    for name, config in R.read_json(R.MANIFEST).items():
        if a.weld or a.gate:
            rc = R.run_tool([R.HERE / "f1" / "waitfor.py", "--ram", 3], a.out / f"{name}.wait.log")
            if rc:
                raise RuntimeError(f"{name}: resource wait failed")
        combined[name] = run_job(a, name, config, baseline[name], spec[JOB_KEYS.get(name, name)])
        R.write_json(a.out / "summary.json", combined)


if __name__ == "__main__":
    main()
