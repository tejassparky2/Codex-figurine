#!/usr/bin/env python3
"""One preview renderer, on the EXPORTED file: fixed sheets for every job (docs/WORKFLOW_V2.md S6, RULES 6.4, 7).

    python scripts/preview_sheets.py Part.3mf [more.3mf ...] -o out_dir [--measure intake/measure.json]
        [--palette palette.json] [--nozzle 0.4] [--slicer-hex]

Reads the paint_color 3MF back from disk (all meshes; several files are shown together), or a working .npz with
--palette.  Filament colours only, flat-lit, plain white background; never the Tripo texture (RULES 7.1, 7.2, 7.5).
Skin is shown in the preview hex #DEA485 unless --slicer-hex (RULES 9.10).

Sheets (PNG):
  hero_front.png       straight front, full figure (RULES 7.3)
  turnaround.png       front / right / back / left at ONE scale (RULES 7.4)
  face_<id>.png        per head, in its FACE frame: finished | as printed
  eyes.png             every eye of every head side by side at ONE scale (same mm per pixel), finished over as-printed
  labels_front.png     unlit paint only (no shading), for leak checks
"As printed" removes every feature narrower than one nozzle line in that view and gives it to the surrounding
colour.  It is an estimate of what a 0.4 mm line cannot draw, not a slice: print_gate.py --slice stays the proof.

Heads: with --measure the face frames of intake are used (the file must be in the intake frame: same height, not
tilted).  Without it faces and eyes are detected on the coloured render itself; a head that is not found gets no
face sheet and is named in the output.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import intake as IN  # noqa: E402
from pipeline import model as MD  # noqa: E402
from pipeline import rules as R  # noqa: E402


def load_all(paths, palette, slicer_hex):
    """Several files -> one V, F, per-face RGB."""
    Vs, Fs, Cs, off = [], [], [], 0
    for p in paths:
        m = MD.load(p, palette)
        if not m.hexes:
            raise SystemExit(f"{p}: no palette (pass --palette for .npz)")
        pal = np.stack([MD.hex_rgb(h) for h in m.hexes])
        if not slicer_hex:
            for spool, prev in R.PREVIEW_HEX.items():     # skin spools as printed
                sl = MD.hex_rgb(R.SKIN_SLICER_HEX if spool == "Apricot" else R.SHELF[spool])
                pal[np.linalg.norm(pal - sl[None], axis=1) < 12] = MD.hex_rgb(prev)
        Vs.append(m.V); Fs.append(m.F + off); Cs.append(pal[np.clip(m.L, 0, len(pal) - 1)].astype(np.uint8))
        off += len(m.V)
    return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Cs)


def shade(maps, C, lit=True):
    ids = maps["ids"]
    img = C[np.maximum(ids, 0)].astype(np.float32)
    if lit:
        img *= 0.62 + 0.38 * maps["clay"][..., :1].astype(np.float32) / 255.0 / 0.93
    img[ids < 0] = 255
    return np.clip(img, 0, 255).astype(np.uint8)


def as_printed(maps, C, ppm, nozzle):
    """Features narrower than one nozzle line vanish into what surrounds them (in this view)."""
    ids = maps["ids"]
    key = C[np.maximum(ids, 0)].astype(np.int64) @ np.array([65536, 256, 1])
    key[ids < 0] = -1
    k = max(1, int(round(nozzle * ppm / 2)))
    yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
    disk = (yy ** 2 + xx ** 2) <= k * k
    lost = np.zeros(key.shape, bool)
    for c in np.unique(key):
        if c < 0:
            continue
        m = key == c
        lost |= m & ~ndi.binary_opening(m, structure=disk)
    idx = ndi.distance_transform_edt(lost | (key < 0), return_distances=False, return_indices=True)
    out = key.copy()
    out[lost] = key[tuple(idx)][lost]
    rgb = np.stack([(out >> 16) & 255, (out >> 8) & 255, out & 255], -1).astype(np.float32)
    rgb *= 0.62 + 0.38 * maps["clay"][..., :1].astype(np.float32) / 255.0 / 0.93
    rgb[ids < 0] = 255
    return np.clip(rgb, 0, 255).astype(np.uint8), float(lost.sum() / ppm ** 2)


def label_strip(images, labels, pad=34):
    from PIL import Image, ImageDraw
    H = max(i.shape[0] for i in images)
    W = sum(i.shape[1] for i in images)
    im = Image.new("RGB", (W, H + pad), "white")
    d = ImageDraw.Draw(im)
    x = 0
    for a, lb in zip(images, labels):
        im.paste(Image.fromarray(a), (x, pad))
        d.text((x + 8, 10), lb, fill=(0, 0, 0))
        x += a.shape[1]
    return im


def find_heads(o, C, lo, hi, V, F, log):
    """Head frames from the coloured render itself (no measure.json)."""
    ppm = float(np.clip(1500.0 / (hi[2] - lo[2]), 4.0, 16.0))
    m, fr = IN.world_view(o, lo, hi, 0, ppm, ("clay", "height"))
    img = shade(m, C)
    heads = {}
    for i, (x, y, w, h) in enumerate(sorted(IN.detect_faces(img), key=lambda r: r[0])):
        c3 = IN.px_to_world([x, x + w], [y, y + h], [0, 0], fr, ppm)
        box = [float(c3[0][0]), float(c3[1][0]), float(c3[1][2]), float(c3[0][2])]
        ph = float(np.clip(700.0 / (box[1] - box[0]), 8.0, 60.0))
        hm, frh = IN.world_view(o, lo, hi, 0, ph, ("clay", "height"), box=box)
        ey = IN.detect_eyes(shade(hm, C))
        if ey is None:
            log(f"person{i + 1}: eyes not found on the coloured render; no face sheet (give --measure)")
            continue
        hf = IN._fill(hm["height"])
        pw = [IN.px_to_world([e[0]], [e[1]], [hf[int(e[1]), int(e[0])]], frh, ph)[0] for e in ey]
        org, eu, ev, en, d = IN.face_frame(pw[0], pw[1], np.array([0, -1.0, 0]))
        heads[f"person{i + 1}"] = {"origin": org.tolist(), "right": eu.tolist(), "up": ev.tolist(), "normal": en.tolist(),
                                   "interocular_mm": d}
    return heads


def main(argv=None):
    from PIL import Image
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("models", nargs="+"); ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--measure"); ap.add_argument("--palette"); ap.add_argument("--nozzle", type=float, default=R.NOZZLE_MM)
    ap.add_argument("--slicer-hex", action="store_true"); ap.add_argument("--face-ppm", type=float, default=30.0)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    V, F, C = load_all(a.models, a.palette, a.slicer_hex)
    o = IN.Ortho(V, F, np.zeros((len(V), 3), np.uint8))
    lo, hi = V.min(0).astype(float), V.max(0).astype(float)
    ppm = float(np.clip(1600.0 / (hi[2] - lo[2]), 4.0, 20.0))
    sides = []
    for az in (0, 90, 180, 270):
        m, _ = IN.world_view(o, lo, hi, az, ppm, ("clay", "height"))
        sides.append(shade(m, C))
        if az == 0:
            Image.fromarray(sides[0]).save(out / "hero_front.png")
            Image.fromarray(shade(m, C, lit=False)).save(out / "labels_front.png")
    label_strip(sides, ["Front", "Right side (figure's left)", "Back", "Left side (figure's right)"]).save(out / "turnaround.png")
    wrote = ["hero_front.png", "turnaround.png", "labels_front.png"]
    if a.measure:
        heads = {k: h for k, h in json.loads(Path(a.measure).read_text(encoding="utf-8")).get("heads", {}).items()
                 if "origin" in h}
    else:
        heads = find_heads(o, C, lo, hi, V, F, print)
    if not heads:
        print("no head frames: face and eye sheets skipped (statue, or give --measure)")
    eye_fin, eye_prn, eye_lab = [], [], []
    dmax = max([h["interocular_mm"] for h in heads.values()] + [1.0])
    for pid, h in heads.items():
        org, eu, ev, en = (np.asarray(h[k], float) for k in ("origin", "right", "up", "normal"))
        d = h["interocular_mm"]
        m = o.maps(org - 0.45 * d * ev, eu, ev, en, 1.5 * d, 1.75 * d, a.face_ppm, ("clay", "height"))
        fin = shade(m, C)
        prn, lost = as_printed(m, C, a.face_ppm, a.nozzle)
        label_strip([fin, prn], [f"{pid}: finished", f"{pid}: as printed with a {a.nozzle} mm nozzle (estimate; "
                                                      f"{lost:.1f} mm2 too thin to print)"]).save(out / f"face_{pid}.png")
        wrote.append(f"face_{pid}.png")
        for sx, nm in ((-0.5, "left"), (0.5, "right")):      # every eye in the same window in mm, at 40 px/mm
            me = o.maps(org + sx * d * eu, eu, ev, en, 0.36 * dmax, 0.27 * dmax, 40.0, ("clay", "height"))
            eye_fin.append(shade(me, C))
            eye_prn.append(as_printed(me, C, 40.0, a.nozzle)[0])
            eye_lab.append(f"{pid} {nm}")
    if eye_fin:
        top = label_strip(eye_fin, eye_lab)
        bot = label_strip(eye_prn, ["as printed"] * len(eye_prn))
        im = Image.new("RGB", (top.width, top.height + bot.height), "white")
        im.paste(top, (0, 0)); im.paste(bot, (0, top.height))
        im.save(out / "eyes.png")
        wrote.append("eyes.png")
    print(f"{len(F):,} faces from {len(a.models)} file(s); wrote to {out}: " + ", ".join(wrote))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
