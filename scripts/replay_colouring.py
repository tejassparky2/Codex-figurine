"""Replay the owner's colour checks on archived jobs without changing their data."""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO))
from pipeline import fixtures, job, model, objects  # noqa: E402

MANIFEST = REPO / "docs" / "experiments" / "replay_jobs.json"
YAWS = (0, -35, 35, -60, 60, -90, 90, 180)


def read_json(path):
    return path.exists() and json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def tally(rows):
    todo = sum(row["kind"] == "todo" for row in rows)
    return {"total": len(rows), "scored": len(rows) - todo, "todo": todo,
            "pass": sum(row["status"] == "PASS" for row in rows),
            "absent": sum(row["detail"] == "ABSENT in every file given" for row in rows)}


def replay_circles(root, sources, models, names):
    """Keep historical expectations visible. Score each ID once in the combined view."""
    snapshots, combined, checked = {}, {}, {}
    digests = {}
    for name in sources:
        file = root / name
        doc = fixtures.load(file, names)
        digests[name] = hashlib.sha256(file.read_bytes()).hexdigest()
        rows = []
        for fixture in doc["fixtures"]:
            key = json.dumps([doc["palette"], fixture], sort_keys=True)
            if key not in checked:
                row = fixtures.check(models, {**doc, "fixtures": [fixture]})[0][0]
                checked[key] = dict(row, round=fixture.get("round"))
            rows.append(checked[key])
        if len({row["id"] for row in rows}) != len(rows):
            raise ValueError(f"{name}: duplicate fixture IDs")
        snapshots[name] = {"summary": tally(rows), "rows": rows}
        for row in rows:
            key = row["id"]
            if key not in combined or combined[key]["kind"] == "todo":
                combined[key] = dict(row, expectations=name)
    rows = list(combined.values())
    return {"summary": tally(rows), "rows": rows, "snapshots": snapshots, "file_hashes": digests}


def prepare(root, metadata, spec, target):
    """Materialize only meshes that need labels, scaling or external protection."""
    original = root / spec["mesh"]
    if set(spec) == {"mesh"}:
        return original
    with np.load(original) as src:
        arrays = {k: src[k] for k in src.files}
    if "labels" in spec:
        arrays["l"] = np.load(root / spec["labels"])
        arrays.setdefault("parent", np.arange(len(arrays["f"]), dtype=np.int32))
    if "protect" in spec:
        arrays["protect"] = np.load(root / spec["protect"])
    if "scale_to" in spec:
        height = job.load(metadata / spec["scale_to"])["height_mm"]
        arrays["v"] = (arrays["v"] * (height / np.ptp(arrays["v"][:, 2]))).astype(np.float32)
    np.savez(target, **arrays)
    return target


def run_tool(argv, log):
    with log.open("w", encoding="utf-8") as stream:
        run = subprocess.run([sys.executable, "-X", "utf8", *map(str, argv)],
                             stdout=stream, stderr=subprocess.STDOUT, cwd=log.parent)
    return run.returncode


def scan(path, palette, out, name):
    report = out / f"{name}.autocheck.json"
    report.unlink(missing_ok=True)
    with np.load(path) as src:
        extra = []
        if "protect" in src.files:
            mask = out / f"{name}.protect.npy"
            np.save(mask, src["protect"])
            extra = ["--protect", mask]
    rc = run_tool([HERE / "autocheck.py", path, "--palette", palette, "--report", report,
                   "--kinds", "island,strand,jaggy,contact", *extra], out / f"{name}.autocheck.log")
    if rc not in (0, 1) or not report.is_file():
        raise RuntimeError(f"autocheck failed for {path}; see {name}.autocheck.log")
    findings = read_json(report)["rounds"][0]
    return {"count": len(findings), "by_kind": dict(Counter(f["kind"] for f in findings)),
            "report": report.name}


def gate(metadata, config, paths, out, jobs=None):
    if "job" not in config:
        return {"status": "not run", "reason": "no JOB.yaml for the archived whole-model scan"}
    job_file = metadata / config["job"]
    exports = out / "export"
    exports.mkdir()
    # Give the exporter stable part names even when the archived filenames differ.
    named_inputs = []
    for name, path in paths.items():
        dest = exports / f"{name}.npz"
        shutil.copyfile(path, dest)
        named_inputs.append(dest)
    tilt = read_json(metadata / config["print_plan"])["tried"][0]["tilt"]
    rc = run_tool([HERE / "fig.py", "export", job_file, exports, *named_inputs, "--no-gate", "--tilt", tilt],
                  out / "export.log")
    plans = {p.name: read_json(p) for p in exports.glob("*.plan.json")}
    if rc:
        return {"status": "FAIL", "reason": "export failed; see export.log", "plans": plans}
    models = [next(exports.glob(f"*-{p.stem}-U1.3mf")) for p in named_inputs]
    tilts = {plan["tilt_deg"] for plan in plans.values()}
    if len(tilts) != 1:
        return {"status": "not run", "reason": "combined gate requires a common part tilt", "plans": plans}
    report = out / "gate.json"
    extra = []
    if jobs is not None:
        extra = ["--jobs", jobs]
        rc = run_tool([HERE / "f1" / "waitfor.py", "--ram", 3, "--orca"], out / "gate.wait.log")
        if rc:
            return {"status": "error", "reason": "resource wait failed", "plans": plans}
    rc = run_tool([HERE / "fig.py", "gate", job_file, *models, "--npz", *named_inputs,
                   "--tilt", tilts.pop(), "--slice", "--report", report, *extra], out / "gate.log")
    result = read_json(report)
    if not result:
        return {"status": "error", "reason": "gate produced no report; see gate.log"}
    return {"status": "FAIL" if rc else "PASS", "checks": result,
            "plans": plans}


def painted_eye_balance(renderer, face_labels, mesh, names, measured, scale):
    """Compare visible black and white areas inside the archived sculpt openings."""
    from PIL import Image, ImageDraw

    slots = {colour: model.colour_index(mesh, names, colour) for colour in ("black", "white")}
    result = {}
    for person, head in measured["heads"].items():
        if not all(head.get(f"eye_{side}", {}).get("outline_uv") for side in ("l", "r")):
            continue
        origin = np.asarray(head["origin"]) * scale
        right, up, normal = (np.asarray(head[key]) for key in ("right", "up", "normal"))
        eyes = {}
        for side in ("l", "r"):
            outline = np.asarray(head[f"eye_{side}"]["outline_uv"]) * scale
            lo, hi = outline.min(axis=0), outline.max(axis=0)
            centre = (lo + hi) / 2
            half_u, half_v = (hi - lo) / 2 + 0.15
            ppm = 40.0
            maps = renderer.maps(origin + centre[0] * right + centre[1] * up,
                                 right, up, normal, half_u, half_v, ppm, ("ids",))
            ids = maps["ids"]
            xy = np.column_stack((outline[:, 0] - centre[0] + half_u, centre[1] + half_v - outline[:, 1]))
            mask = Image.new("1", (ids.shape[1], ids.shape[0]))
            ImageDraw.Draw(mask).polygon(list(map(tuple, xy * ppm - 0.5)), fill=1)
            inside = np.asarray(mask)
            picked = ids[inside & (ids >= 0)]
            areas = {f"{colour}_mm2": round(np.count_nonzero(face_labels[picked] == slot) / ppm**2, 3)
                     for colour, slot in slots.items()}
            eyes[side] = {"coverage": round(len(picked) / max(1, int(inside.sum())), 3), **areas}
        result[person] = {"left": eyes["l"], "right": eyes["r"],
                          "abs_diff_mm2": {c: round(abs(eyes["l"][c] - eyes["r"][c]), 3)
                                           for c in ("black_mm2", "white_mm2")}}
    return result


def render(models, art, out, eye_input=None):
    from PIL import Image
    from pipeline import intake
    from preview_sheets import label_strip, shade

    vertices = np.concatenate([m.V for m in models])
    offsets = np.cumsum([0] + [len(m.V) for m in models[:-1]])
    faces = np.concatenate([m.F + int(o) for m, o in zip(models, offsets)])
    colours = np.concatenate([np.stack([model.hex_rgb(h) for h in m.hexes])[m.L]
                              for m in models]).astype(np.uint8)
    renderer = intake.Ortho(vertices, faces, np.zeros_like(vertices, dtype=np.uint8))
    lo, hi = vertices.min(axis=0), vertices.max(axis=0)
    ppm = 700.0 / (hi[2] - lo[2])
    pairs = []
    with Image.open(art) as src:
        approved = src.convert("RGBA")
        approved.thumbnail((740, 714))
        white = Image.new("RGB", approved.size, "white")
        white.paste(approved, mask=approved.getchannel("A"))
    for yaw in YAWS:
        maps, _ = intake.world_view(renderer, lo, hi, yaw, ppm, ("clay", "ids"))
        images = [maps["clay"], shade(maps, colours)]
        labels = [f"Grey sculpt, yaw {yaw}", f"Painted, yaw {yaw}"]
        if yaw == 0:
            images.append(np.asarray(white))
            labels.append("Approved front art")
        sheet = label_strip(images, labels)
        sheet.save(out / f"yaw_{yaw:+04}.jpg", quality=92)
        if yaw != 0:
            pairs.append(np.asarray(sheet))
    # The side/back overview is small enough to scan without opening every full-resolution panel.
    thumbs = []
    for pair in pairs:
        im = Image.fromarray(pair)
        im.thumbnail((460, 250))
        thumbs.append(im)
    overview = Image.new("RGB", (4 * 460, 2 * 250), "white")
    for i, im in enumerate(thumbs):
        overview.paste(im, ((i % 4) * 460, (i // 4) * 250))
    overview.save(out / "side_overview.jpg", quality=92)
    eyes = None
    if eye_input:
        names, measured, scale = eye_input
        labels = np.concatenate([m.L for m in models])
        eyes = painted_eye_balance(renderer, labels, models[0], names, measured, scale)
    renderer.ctx.release()
    return eyes


def snapshot(root, config, target):
    """Freeze scoring and print metadata, excluding art and meshes."""
    sources = {*config["circles"], config["objects"]}
    sources.update(config[key] for key in ("palette", "job", "print_plan", "measure") if key in config)
    if "job" in config:
        spec = job.load(root / config["job"])
        files = spec.get("files") or {}
        sources.update(str(Path(config["job"]).parent / files.get(key, f"{key}.json"))
                       for key in ("circles", "objects", "declared"))
        sources.add(str(Path(config["job"]).with_name("JOB.lock.yaml")))
    for relative in sources:
        source = root / relative
        if source.is_file():
            dest = target / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def restored_inputs(prior, result, baseline_dir, candidate_dir, job_root):
    """Verify equivalent original paint using the previous prepared replay evidence."""
    from pipeline.replay_equivalence import compare
    if prior["inputs"].keys() != result["inputs"].keys():
        raise ValueError("restored replay has different parts")
    reports = {}
    for part, spec in result["inputs"].items():
        old_spec = prior["inputs"][part]
        old_hashes = {k: prior["source_hashes"][old_spec[k]] for k in ("mesh", "labels", "protect") if k in old_spec}
        new_hashes = {k: result["source_hashes"][spec[k]] for k in ("mesh", "labels", "protect") if k in spec}
        if old_spec == spec and old_hashes == new_hashes:
            continue
        before = prior.get("paint_hashes", {}).get(part)
        after = result.get("paint_hashes", {}).get(part)
        if before and before == after:
            reports[part] = {"method": "same prepared paint hash", "accepted": True,
                             "paint_sha256": before, "old_source_sha256": old_hashes, "new_source_sha256": new_hashes}
            continue
        old = baseline_dir / f"{part}.input.npz"
        new = candidate_dir / f"{part}.input.npz"
        if not new.is_file() and set(spec) == {"mesh"}:
            new = job_root / spec["mesh"]
        if not old.is_file() or not new.is_file():
            raise ValueError(f"{part}: changed archive needs both prepared input meshes for paint comparison")
        digest = file_hash(old)
        saved = prior.get("prepared_hashes", {}).get(part)
        if saved is not None and digest != saved:
            raise ValueError(f"{part}: previous prepared input fails its saved checksum")
        report = compare(old, new)
        reports[part] = {**report, "old_source_sha256": old_hashes, "new_source_sha256": new_hashes,
                         "old_prepared_sha256": digest, "new_prepared_sha256": file_hash(new),
                         "old_prepared_hash_verified": saved is not None}
    return reports


def score(root, metadata, config, out, args):
    names = model.read_names(metadata / config["job"]) if "job" in config else {}
    if "palette" in config:
        colours = model.read_palette(metadata / config["palette"])
    else:
        file_names = model.read_names(metadata / config["circles"][0])
        colours = [file_names[name][0] for name in config["palette_names"]]
    palette = out / "palette.json"
    write_json(palette, colours)
    specs = config[args.stage]
    from pipeline.replay_equivalence import paint_hash
    paths, prepared_hashes, paint_hashes = {}, {}, {}
    for name, spec in specs.items():
        prepared = out / f"{name}.input.npz"
        path = prepare(root, metadata, spec, prepared)
        if path == prepared:
            prepared_hashes[name] = file_hash(path)
        paint_hashes[name] = paint_hash(path)
        if args.method:
            target = out / f"{name}.candidate.npz"
            rc = run_tool([args.method, path, target, *args.method_arg], out / f"{name}.method.log")
            if rc or not target.is_file():
                raise RuntimeError(f"method failed for {path}; see {name}.method.log")
            path = target
        paths[name] = path
    models = [replace(model.load(path, palette), source=name) for name, path in paths.items()]
    for mesh in models:
        if mesh.L.shape != (mesh.nf,) or mesh.L.min() < 0 or mesh.L.max() >= len(colours):
            raise ValueError(f"{mesh.source}: invalid face labels for this palette")
    source_hashes = {spec[k]: file_hash(root / spec[k])
                     for spec in specs.values() for k in ("mesh", "labels", "protect") if k in spec}
    metadata_hashes = {p.relative_to(metadata).as_posix(): file_hash(p) for p in metadata.rglob("*") if p.is_file()}
    method = {"script": args.method.name, "sha256": file_hash(args.method), "args": args.method_arg} if args.method else None
    result = {"inputs": specs, "source_hashes": source_hashes, "metadata_hashes": metadata_hashes, "prepared_hashes": prepared_hashes, "paint_hashes": paint_hashes, "method": method,
              "circles": replay_circles(metadata, config["circles"], models, names)}
    summary = result["circles"]["summary"]
    print(f"  circles: {summary['pass']}/{summary['scored']} scored, {summary['todo']} todo, "
          f"{summary['absent']} absent", flush=True)
    obj_path = metadata / config["objects"]
    if obj_path.is_file():
        manifest = objects.load(obj_path, names)
        rows, failed = objects.check([(m, {}) for m in models], manifest)
        result["objects"] = {"failed": failed, "total": len(rows), "rows": rows}
    else:
        result["objects"] = {"status": "not run", "reason": "object manifest unavailable"}
    result["surface"] = {m.source: objects.summary(m) for m in models}
    del models
    if "leak_score" in config:
        report = out / "family_leak_score.json"
        rc = run_tool([root / config["leak_score"], paths["whole"], "--json", report], out / "family_leak_score.log")
        result["family_leak_score"] = read_json(report) if not rc and report.is_file() else {
            "status": "error", "reason": "see family_leak_score.log"}
    result["autocheck"] = {n: scan(p, palette, out, n) for n, p in paths.items()} if args.autocheck else None
    result["gate"] = gate(metadata, config, paths, out, getattr(args, "gate_jobs", None)) if args.gate else {"status": "not run"}
    if args.render:
        import gc
        gc.collect()
        eye_input = None
        if "measure" in config:
            measured = read_json(metadata / config["measure"])
            scale = job.load(metadata / config["job"])["height_mm"] / measured["height_mm"]
            eye_input = (names, measured, scale)
        result["painted_eye_balance"] = render([model.load(p, palette) for p in paths.values()],
                                               root / config["art"], out, eye_input)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--projects", type=Path, required=True, help="main repository's read-only projects directory")
    parser.add_argument("--out", type=Path, required=True, help="new folder inside this worktree's projects directory")
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--jobs", nargs="+")
    parser.add_argument("--stage", choices=("early", "reference"), default="early")
    parser.add_argument("--method", type=Path, help="Python script accepting input.npz output.npz with identical settings")
    parser.add_argument("--method-arg", action="append", default=[], help="argument applied to the method on every job")
    parser.add_argument("--metadata-from", type=Path, help="reuse the metadata directory from a previous replay")
    parser.add_argument("--against", type=Path, help="previous summary.json with the same inputs or verifiably equivalent restored paint")
    parser.add_argument("--autocheck", action="store_true")
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--gate", action="store_true", help="export and slice in the output folder")
    args = parser.parse_args()
    args.projects = args.projects.resolve()
    args.out = args.out.resolve()
    args.method = args.method.resolve() if args.method else None
    if not args.out.is_relative_to(REPO / "projects") or args.out.is_relative_to(args.projects):
        parser.error("--out must be inside this worktree's projects directory and outside the input tree")
    configs = read_json(args.manifest)
    selected = args.jobs or list(configs)
    if invalid := set(selected) - configs.keys():
        parser.error(f"unknown jobs: {', '.join(sorted(invalid))}")
    if args.method_arg and not args.method:
        parser.error("--method-arg needs --method")
    if args.method and args.stage != "early":
        parser.error("methods run on the early inputs")
    previous = read_json(args.against) if args.against else {}
    if args.against and not set(selected) <= previous.keys():
        parser.error("--against summary must cover every selected job")
    if len(set(selected)) != len(selected):
        parser.error("each job may be selected once")
    args.out.mkdir(parents=True, exist_ok=False)
    metadata = args.out / "metadata"
    metadata_from = args.metadata_from or (args.against.parent / "metadata" if args.against else None)
    for name in selected:
        source = metadata_from / name if metadata_from else args.projects / name
        snapshot(source, configs[name], metadata / name)
    results = {}
    for name in selected:
        print(name, flush=True)
        out = args.out / name
        out.mkdir()
        result = score(args.projects / name, metadata / name, configs[name], out, args)
        if name in previous:
            prior = previous[name]
            if prior["metadata_hashes"] != result["metadata_hashes"]:
                raise ValueError(f"{name}: comparison used different scoring or print metadata")
            if prior["inputs"] != result["inputs"] or prior["source_hashes"] != result["source_hashes"]:
                equivalent = restored_inputs(prior, result, args.against.parent / name, out, args.projects / name)
                result["input_equivalence"] = equivalent
                if not equivalent or not all(part["accepted"] for part in equivalent.values()):
                    write_json(out / "input_equivalence_failed.json", equivalent)
                    raise ValueError(f"{name}: restored paint differs; see {out / 'input_equivalence_failed.json'}")
            old_rows = {r["id"]: r for r in prior["circles"]["rows"]}
            new_rows = {r["id"]: r for r in result["circles"]["rows"]}
            if old_rows.keys() != new_rows.keys():
                raise ValueError(f"{name}: comparison used different fixture IDs")
            result["circle_changes"] = {
                "fixed": [k for k, r in new_rows.items() if r["status"] == "PASS" and old_rows[k]["status"] != "PASS"],
                "regressed": [k for k, r in old_rows.items() if r["status"] == "PASS" and new_rows[k]["status"] != "PASS"],
            }
        results[name] = result
        write_json(out / "score.json", result)
        write_json(args.out / "summary.json", results)


if __name__ == "__main__":
    main()
