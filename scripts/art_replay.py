"""Rescore the replay from archived painted targets with controlled registration."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

import replay_colouring as replay
from pipeline import intake, model
from pipeline.art_agreement import compare_bands
from preview_sheets import label_strip, shade

PPM = 10
DEPTH_TOL_MM = 0.15


def load_parts(parts, projects, baseline, job, palette, stage):
    vertices, faces, labels = [], [], []
    offset = 0
    for name, spec in parts.items():
        prepared = baseline / job / f"{name}.input.npz"
        path = prepared if stage == "early" and prepared.is_file() else projects / job / spec["mesh"]
        m = model.load(path, palette)
        vertices.append(m.V)
        faces.append(m.F + offset)
        labels.append(m.L)
        offset += len(m.V)
    return np.concatenate(vertices), np.concatenate(faces), np.concatenate(labels)


def views(mesh, lo, hi, rgb):
    v, f, labels = mesh
    renderer = intake.Ortho(v, f, np.zeros_like(v, dtype=np.uint8))
    output = []
    for yaw in replay.YAWS:
        maps, frame = intake.world_view(renderer, lo, hi, yaw, PPM, ("clay", "height"))
        ids = maps["ids"]
        paint = np.where(ids >= 0, labels[ids.clip(0)], -1)
        output.append((paint, maps["height"], maps["clay"], shade(maps, rgb[labels]), frame))
    renderer.ctx.release()
    return output


def crops(found, early, target, out, yaw):
    """Tile a close-up of every newly failing patch visible in this yaw."""
    if not found:
        return
    names = ("Grey sculpt", "Early paint", "Archived design")
    h, w = early[0].shape
    for page in range(0, len(found), 6):
        shown = found[page:page + 6]
        canvas = Image.new("RGB", (540, 166 * len(shown)), "white")
        for i, row in enumerate(shown):
            x, y, ww, hh = row["box_xywh"]
            margin = int(2 * PPM)
            bounds = np.s_[max(0, y - margin):min(h, y + hh + margin),
                           max(0, x - margin):min(w, x + ww + margin)]
            images = []
            for pixels in (early[2][bounds], early[3][bounds], target[3][bounds]):
                image = Image.fromarray(pixels)
                factor = min(174 / image.width, 128 / image.height)
                image = image.resize((max(1, round(image.width * factor)), max(1, round(image.height * factor))))
                padded = Image.new("RGB", (180, 132), "white")
                padded.paste(image, ((180 - image.width) // 2, (132 - image.height) // 2))
                images.append(np.asarray(padded))
            tile = label_strip(images, names)
            tile.thumbnail((540, 166))
            canvas.paste(tile, (0, 166 * i))
        canvas.save(out / f"yaw_{yaw:+04d}_{page // 6:02d}.jpg", quality=89)


def compare_job(a, job, spec):
    palette = a.baseline / job / "palette.json"
    rgb = np.stack([model.hex_rgb(h) for h in model.read_palette(palette)])
    start = load_parts(spec["early"], a.projects, a.baseline, job, palette, "early")
    finish = load_parts(spec["reference"], a.projects, a.baseline, job, palette, "reference")
    lo = np.minimum(start[0].min(0), finish[0].min(0))
    hi = np.maximum(start[0].max(0), finish[0].max(0))
    early_views = views(start, lo, hi, rgb)
    del start
    target_views = views(finish, lo, hi, rgb)
    del finish
    out = a.out / job
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for yaw, first, second in zip(replay.YAWS, early_views, target_views):
        early, early_depth, _, _, frame = first
        target, target_depth, _, _, _ = second
        shared = (early >= 0) & (target >= 0) & (np.abs(early_depth - target_depth) <= DEPTH_TOL_MM)
        fixed, old, rep = compare_bands(target, early, shared & (early != target), PPM)
        rep.update(yaw=yaw, shared_pixels=int(shared.sum()))
        for patch in rep["new_failures"]:
            x, y, w, h = patch["box_xywh"]
            yy, xx = np.nonzero((fixed & ~old)[y:y+h, x:x+w])
            if len(xx):
                xx, yy = xx + x, yy + y
                points = intake.px_to_world(xx, yy, target_depth[yy, xx], frame, PPM)
                patch["model_centre_mm"] = points.mean(0).round(3).tolist()
        crops(rep["new_failures"], first, second, out, yaw)
        rows.append(rep)
    replay.write_json(out / "report.json", rows)
    print(job, "front", len(rows[0]["new_failures"]), "all yaws", sum(len(r["new_failures"]) for r in rows), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--projects", required=True, type=Path)
    p.add_argument("--baseline", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args()
    output = a.out.resolve()
    if not output.is_relative_to(replay.REPO) or output.is_relative_to(a.projects.resolve()):
        p.error("--out must be inside the worktree and outside the input tree")
    for job, spec in replay.read_json(replay.MANIFEST).items():
        compare_job(a, job, spec)


if __name__ == "__main__":
    main()
