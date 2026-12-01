#!/usr/bin/env python3
"""Owner circles -> regression fixtures, checked on the EXPORTED 3MF.

    # 1. a check render with its camera saved next to it (<png>.cam.json)
    python scripts/circles.py render model.npz --palette palette.json -o out_dir \
        --view gp_face 0 -90 -40 96 135 [--view NAME ANGLE X0 X1 Z0 Z1 ...] [--unlit]

    # 2a. a circled screenshot -> fixture stubs (kind "todo") + an overlay image to confirm the positions
    python scripts/circles.py from-screenshot shot.jpg --model model.npz --palette palette.json \
        --ref sent_render.png [--ref-cam cam.json | --view NAME ANGLE X0 X1 Z0 Z1] \
        --circles circles.json --round 10 --prefix gp
    # 2b. or one circle by hand, from a pixel of a render made in step 1
    python scripts/circles.py add --model model.npz --palette palette.json --cam out_dir/gp_face.png.cam.json \
        --px 812 440 --r-px 40 --circles circles.json --id r10-gp-temple --note "temple arm near the hinge" \
        --expect clean_boundary:skin,black

    # 3. the gate: every fixture, on the files the owner gets (several part files are fine)
    python scripts/circles.py check Part-A.3mf Part-B.3mf --circles circles.json [--report out.json]
    python scripts/circles.py check whole/final_cut.npz --palette palette.json --circles circles.json

    # 4. paint in the 3MF == labels in the working file, triangle for triangle
    python scripts/circles.py readback Part-A.3mf --npz part_a_final.npz [--to-slot 0,1,2,3,2]

Why (owner, family 70th round 10: "Still there are leaks"): the same spots were circled round after round because
nothing replayed them.  A fixture is a 3D point + radius + expectation (pipeline/fixtures.py), so it survives every
rebuild and is checked on the file that is delivered.  Exit code 1 = at least one fixture fails: do not send.
--expect forms:  colour:skin   not:black   clean_boundary:skin,black[,+white]   todo     (+name = also allowed)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import fixtures as FX  # noqa: E402
from pipeline import model as MD  # noqa: E402
from pipeline.camera import Camera, first_hit  # noqa: E402


# ------------------------------------------------------------------ helpers ---
def parse_expect(s):
    kind, _, rest = s.partition(":")
    if kind == "todo":
        return {"kind": "todo"}
    if kind in ("colour", "color"):
        return {"kind": "colour", "colour": rest, "min_share": 0.98}
    if kind == "not":
        return {"kind": "not", "colour": rest, "max_mm2": 0.05}
    if kind == "clean_boundary":
        parts = [p for p in rest.split(",") if p]
        return {"kind": "clean_boundary", "colours": [p for p in parts if not p.startswith("+")],
                "allow": [p[1:] for p in parts if p.startswith("+")], "max_islands": 0}
    raise SystemExit(f"--expect: unknown form '{s}'")


def open_circles(path, job="", names=None):
    """names (from --names) fill what the file's palette block lacks, and are saved with it."""
    p = Path(path)
    d = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {"job": job, "palette": {}, "fixtures": []}
    d["palette"] = MD.merge_names(d.get("palette"), names)
    return d


def pixel_to_fixture(model, cam, px, r_px):
    """pixel + pixel radius -> (3D point, radius mm, view_dir) or None when the ray misses."""
    d = cam.rays([px])
    fid, dist = first_hit(model.V, model.F, cam.eye, d)
    if fid[0] < 0:
        return None
    P = np.asarray(cam.eye) + d[0] * dist[0]
    depth = float((P - np.asarray(cam.eye)) @ np.asarray(cam.f))
    r_mm = float(np.clip(r_px * cam.mm_per_px(depth), 0.8, 15.0))
    return [round(float(v), 3) for v in P], round(r_mm, 2), [round(float(v), 4) for v in cam.f]


def seen_colours(model, fx, names):
    row = FX.check_one(model, {**fx, "expect": {"kind": "not", "colour": next(iter(names)), "max_mm2": 1e9}}, names) \
        if names else {}
    return row.get("colours_mm2", {})


def views_from_args(model, raw):
    cams = {}
    for nm, ang, x0, x1, z0, z1 in raw or []:
        cams[nm] = Camera.framed(model.V, float(ang), (float(x0), float(x1), float(z0), float(z1)), name=nm)
    return cams


# ------------------------------------------------------------------ screenshot ---
def red_mask(img_bgr):
    import cv2
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    b, g, r = [img_bgr[..., k].astype(int) for k in range(3)]
    return ((h < 8) | (h > 172)) & (s > 130) & (v > 110) & (r - np.maximum(g, b) > 70)


def _tile(m, k):
    """A loop's inside (bool mask) -> one circle, or several along its long axis when it is elongated, so a long
    loop around a fringe or a mouth is covered end to end."""
    ys, xs = np.nonzero(m)
    P = np.stack([xs, ys], 1).astype(float)
    c = P.mean(0)
    w, vec = np.linalg.eigh(np.cov((P - c).T))
    minor, major = 2 * np.sqrt(np.maximum(w, 1e-9))          # half-axes of the equivalent ellipse
    if major / minor < 1.6:
        return [(float(c[0]), float(c[1]), float(np.sqrt(len(P) / np.pi) + k))]
    n = int(np.ceil(major / minor))
    ax = vec[:, 1]
    t = np.linspace(-(major - minor), major - minor, n)
    return [(float(c[0] + ax[0] * ti), float(c[1] + ax[1] * ti), float(minor + k)) for ti in t]


def red_circles(img_bgr, pen=None):
    """Hand-drawn red loops in a screenshot -> [(cx, cy, r_px)], and the stroke mask.
    pen: a mask of pixels known to be pen (red AND different from the clean reference image).  Without it every
    red pixel counts, so red clothes can give false circles: pass --ref whenever the model has red on it."""
    import cv2
    from scipy import ndimage as ndi
    mask = red_mask(img_bgr) if pen is None else pen
    scale = max(img_bgr.shape[:2]) / 1000.0
    k = max(3, int(round(5 * scale)) | 1)
    stroke = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((k, k), np.uint8)) > 0
    lbl, n = ndi.label(stroke)
    if n:
        sz = ndi.sum(stroke, lbl, range(1, n + 1))
        stroke = np.isin(lbl, 1 + np.flatnonzero(sz >= 60 * scale * scale))
    out = []
    closed = cv2.dilate(stroke.astype(np.uint8), np.ones((k * 2 + 1, k * 2 + 1), np.uint8)) > 0
    drawn, _ = ndi.label(ndi.binary_fill_holes(closed))        # one pen drawing (loop + its inside) = one id

    def loop_of(m):
        ids = drawn[m]
        ids = ids[ids > 0]
        return int(np.bincount(ids).argmax()) if len(ids) else 0
    holes = ndi.binary_fill_holes(closed) & ~closed
    hl, hn = ndi.label(holes)
    claimed = np.zeros_like(stroke)
    for i in range(1, hn + 1):
        m = hl == i
        a = int(m.sum())
        if a < 150 * scale * scale:
            continue
        out += [(*t, loop_of(m)) for t in _tile(m, k)]
        claimed |= cv2.dilate(m.astype(np.uint8), np.ones((k * 4 + 1, k * 4 + 1), np.uint8)) > 0
    lbl, n = ndi.label(stroke)                      # open loops (not closed by the pen): enclosing circle
    for i in range(1, n + 1):
        m = lbl == i
        if (m & claimed).sum() > 0.3 * m.sum():
            continue
        ys, xs = np.nonzero(m)
        if len(xs) < 400 * scale * scale:
            continue
        (cx, cy), rad = cv2.minEnclosingCircle(np.stack([xs, ys], 1).astype(np.float32))
        if rad < 4 * k:                              # a blob, not a loop
            continue
        out.append((float(cx), float(cy), float(rad), loop_of(m)))
    return out, stroke


def pen_by_difference(shot, ref, M):
    """Pen pixels = red in the screenshot AND clearly different from the reference warped onto it."""
    import cv2
    back = cv2.warpPerspective(ref, np.linalg.inv(M), (shot.shape[1], shot.shape[0]), flags=cv2.INTER_AREA,
                               borderMode=cv2.BORDER_REPLICATE)
    diff = cv2.absdiff(cv2.GaussianBlur(shot, (5, 5), 0), cv2.GaussianBlur(back, (5, 5), 0)).max(2)
    k = max(5, int(round(9 * max(shot.shape[:2]) / 1000.0)) | 1)
    ref_red = cv2.dilate(red_mask(back).astype(np.uint8), np.ones((k, k), np.uint8)) > 0
    # a stroke drawn on top of a red garment cannot be told from the garment: such circles need `circles.py add`
    return red_mask(shot) & (diff > 45) & ~ref_red


def register(src_bgr, dst_bgr, src_mask=None, homography=False):
    """Map src pixels to dst pixels.  -> (3x3 matrix, inliers).  Similarity by default (a phone crop of the same
    image); a homography when the two images are different renders of the same view."""
    import cv2
    g1 = cv2.cvtColor(src_bgr, cv2.COLOR_BGR2GRAY)
    g2 = cv2.cvtColor(dst_bgr, cv2.COLOR_BGR2GRAY)
    m1 = None if src_mask is None else (~cv2.dilate(src_mask.astype(np.uint8), np.ones((9, 9), np.uint8))
                                        .astype(bool)).astype(np.uint8) * 255
    best = (None, 0)
    for make in (lambda: cv2.SIFT_create(nfeatures=6000), lambda: cv2.ORB_create(nfeatures=8000)):
        try:
            det = make()
        except Exception:
            continue
        k1, d1 = det.detectAndCompute(g1, m1)
        k2, d2 = det.detectAndCompute(g2, None)
        if d1 is None or d2 is None or len(k1) < 8 or len(k2) < 8:
            continue
        norm = cv2.NORM_L2 if d1.dtype != np.uint8 else cv2.NORM_HAMMING
        mm = cv2.BFMatcher(norm).knnMatch(d1, d2, k=2)
        good = [a for a, b_ in (p for p in mm if len(p) == 2) if a.distance < 0.75 * b_.distance]
        if len(good) < 8:
            continue
        p1 = np.float32([k1[m.queryIdx].pt for m in good])
        p2 = np.float32([k2[m.trainIdx].pt for m in good])
        if homography:
            M, inl = cv2.findHomography(p1, p2, cv2.RANSAC, 4.0)
        else:
            A, inl = cv2.estimateAffinePartial2D(p1, p2, method=cv2.RANSAC, ransacReprojThreshold=3.0)
            M = None if A is None else np.vstack([A, [0, 0, 1]])
        n = 0 if inl is None else int(inl.sum())
        if M is not None and n > best[1]:
            best = (M, n)
        if best[1] >= 40:
            break
    return best


def warp_pt(M, x, y):
    v = M @ np.array([x, y, 1.0])
    return float(v[0] / v[2]), float(v[1] / v[2])


def local_scale(M, x, y):
    a = np.array(warp_pt(M, x, y))
    b = np.array(warp_pt(M, x + 10, y))
    return float(np.linalg.norm(b - a) / 10.0)


# ------------------------------------------------------------------ commands ---
def cmd_render(a):
    from PIL import Image
    from pipeline.render import Renderer
    model = MD.load(a.model, a.palette)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cams = views_from_args(model, a.view) or {"front": Camera.framed(model.V, 0.0, None, 2400, 1700, name="front")}
    R = Renderer(model)
    for nm, cam in cams.items():
        p = out / f"{nm}.png"
        R.save(cam, p, lit=not a.unlit)
        if a.ids:
            np.save(out / f"{nm}.ids.npy", R.ids(cam))
        print("wrote", p, "+ .cam.json")
    _ = Image
    return 0


def cmd_add(a):
    model = MD.load(a.model, a.palette)
    cam = Camera.load(a.cam)
    d = open_circles(a.circles, a.job, MD.read_names(a.names, a.palette))
    got = pixel_to_fixture(model, cam, a.px, a.r_px)
    if got is None:
        raise SystemExit("the pixel does not hit the model")
    at, r_mm, vd = got
    fx = {"id": a.id, "round": a.round, "note": a.note, "at": at, "radius": a.radius or r_mm, "view_dir": vd,
          "expect": parse_expect(a.expect),
          "source": {"camera": a.cam, "pixel": list(a.px)}}
    if any(f["id"] == a.id for f in d["fixtures"]):
        raise SystemExit(f"fixture id '{a.id}' already exists in {a.circles}")
    if d["palette"]:
        FX.validate(fx, d["palette"])
    d["fixtures"].append(fx)
    FX.save(d, a.circles)
    print(f"added {a.id}: at {at}, radius {fx['radius']} mm, expect {fx['expect']}")
    return 0


def cmd_shot(a):
    import cv2
    from pipeline.render import Renderer
    shot = cv2.imread(a.shot)
    if shot is None:
        raise SystemExit(f"cannot read {a.shot}")
    stroke = red_mask(shot)
    model = MD.load(a.model, a.palette)
    M = np.eye(3)
    target = shot
    notes = []
    cam = None
    if a.ref:
        ref = cv2.imread(a.ref)
        M1, n1 = register(shot, ref, stroke)
        if M1 is None or n1 < 12:
            raise SystemExit(f"could not register the screenshot to {a.ref} ({n1} inliers); use `circles.py add`")
        notes.append(f"screenshot -> ref: {n1} inliers")
        M, target = M1, ref
        circ, stroke = red_circles(shot, pen_by_difference(shot, ref, M1))
        cam_path = a.ref_cam or (a.ref + ".cam.json")
        if Path(cam_path).is_file():
            cam = Camera.load(cam_path)
    else:
        circ, stroke = red_circles(shot)
    if not circ:
        raise SystemExit("no red circles found in the screenshot")
    if cam is None:
        if not a.view:
            raise SystemExit("the reference has no .cam.json: give --view NAME ANGLE X0 X1 Z0 Z1 for a matching render")
        nm, ang, x0, x1, z0, z1 = a.view
        cam = Camera.framed(model.V, float(ang), (float(x0), float(x1), float(z0), float(z1)), name=nm)
        ours = cv2.cvtColor(Renderer(model).colour(cam, lit=True), cv2.COLOR_RGB2BGR)
        M2, n2 = register(target, ours, stroke if target is shot else None, homography=True)
        if M2 is None or n2 < 15:
            raise SystemExit(f"could not register the image to our render of view '{nm}' ({n2} inliers); "
                             f"use `circles.py add` with a pixel from `circles.py render`")
        notes.append(f"image -> our render: {n2} inliers (homography; positions good to ~1-2 mm)")
        M = M2 @ M
    d = open_circles(a.circles, a.job, MD.read_names(a.names, a.palette))
    have = {f["id"] for f in d["fixtures"]}
    over = cv2.cvtColor(Renderer(model).colour(cam, lit=True), cv2.COLOR_RGB2BGR)
    added = 0
    loops = {}
    for c in circ:                                            # every circle of one hand-drawn loop -> ONE fixture
        loops.setdefault(c[3] if not a.split_loops else len(loops) + 1000000, []).append(c)
    for i, grp in enumerate(sorted(loops.values(), key=lambda g: (min(c[1] for c in g), min(c[0] for c in g)))):
        hits, r_all = [], []
        for (cx, cy, r, _) in grp:
            px = warp_pt(M, cx, cy)
            r_px = r * local_scale(M, cx, cy)
            got = pixel_to_fixture(model, cam, px, r_px)
            cv2.circle(over, (int(px[0]), int(px[1])), int(max(r_px, 3)), (0, 0, 255), 3)
            if got is not None:
                hits.append((got, px, r_px))
                r_all.append(got[1])
        if not hits:
            print(f"loop {i + 1}: off the model, skipped")
            continue
        mid = np.mean([h[0][0] for h in hits], axis=0)
        hits.sort(key=lambda h: float(np.linalg.norm(np.asarray(h[0][0]) - mid)))
        (at, _, vd), px, r_px = hits[0]
        r_mm = round(float(max(r_all)), 2)
        fid = f"r{a.round}-{a.prefix}-{i + 1}"
        while fid in have:
            fid += "b"
        have.add(fid)
        fx = {"id": fid, "round": a.round, "note": "", "at": at, "radius": r_mm, "view_dir": vd,
              "expect": {"kind": "todo"}, "source": {"image": a.shot, "pixel": [round(px[0], 1), round(px[1], 1)]}}
        if len(hits) > 1:
            fx["more_at"] = [h[0][0] for h in hits[1:]]
        if d["palette"]:
            seen = seen_colours(model, fx, d["palette"])
            fx["seen_mm2"] = seen
            top = sorted(seen, key=seen.get, reverse=True)[:2]
            if len(top) == 2:
                fx["suggest"] = f"clean_boundary:{top[0]},{top[1]}"
        d["fixtures"].append(fx)
        added += 1
        cv2.putText(over, fid, (int(px[0] + r_px), int(px[1])), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        print(f"{fid}: at {at}, radius {r_mm} mm, {len(hits)} circle(s) of one loop, colours there {fx.get('seen_mm2', '?')}")
    FX.save(d, a.circles)
    ov = Path(a.circles).with_suffix("").as_posix() + f"_r{a.round}_{a.prefix}_overlay.png"
    cv2.imwrite(ov, over)
    for n in notes:
        print(n)
    print(f"{added} fixture stub(s) added to {a.circles} with expect = todo; look at {ov}, then write each "
          f"expectation (and a note). A todo fixture fails the check on purpose.")
    return 0


def cmd_check(a):
    try:
        d = FX.load(a.circles, MD.read_names(a.names, a.palette))
    except ValueError as e:
        raise SystemExit(f"circles: {e}")
    models = [MD.load(m, a.palette) for m in a.models]
    rows, fail = FX.check(models, d)
    w = max([len(r["id"]) for r in rows] + [4])
    for r in rows:
        print(f"{r['status']:6s} {r['id']:<{w}s}  {r['kind']:<14s} {r['detail']}" + (f"   [{r['note']}]" if r.get("note") else ""))
    print(f"\n{len(rows) - fail} of {len(rows)} fixtures pass on {', '.join(Path(m).name for m in a.models)}")
    if a.report:
        Path(a.report).write_text(json.dumps({"status": "FAIL" if fail else "PASS", "fail": fail, "rows": rows},
                                             indent=1, default=float), encoding="utf-8")
    if not rows:
        print("no fixtures: nothing was checked")
    return 1 if fail else 0


def cmd_readback(a):
    m = MD.load(a.model)
    ts = [int(x) for x in a.to_slot.split(",")] if a.to_slot else None
    r = MD.readback(m, a.npz, ts)
    print(json.dumps(r, indent=1))
    return 0 if r["ok"] else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    vw = dict(nargs=6, metavar=("NAME", "ANGLE", "X0", "X1", "Z0", "Z1"))

    p = sub.add_parser("render", help="check render(s) with camera sidecars")
    p.add_argument("model"); p.add_argument("--palette"); p.add_argument("-o", "--out", required=True)
    p.add_argument("--view", action="append", **vw); p.add_argument("--unlit", action="store_true")
    p.add_argument("--ids", action="store_true", help="also save the face-id buffer")
    p.set_defaults(fn=cmd_render)

    p = sub.add_parser("add", help="one fixture from a pixel of a render")
    p.add_argument("--model", required=True); p.add_argument("--palette"); p.add_argument("--cam", required=True)
    p.add_argument("--px", nargs=2, type=float, required=True); p.add_argument("--r-px", type=float, default=30.0)
    p.add_argument("--radius", type=float, help="mm; overrides --r-px")
    p.add_argument("--circles", required=True); p.add_argument("--id", required=True)
    p.add_argument("--note", default=""); p.add_argument("--round", type=int, default=0)
    p.add_argument("--names", help="colour names when circles.json has no palette block: 'skin,black,white' in the label order of --palette, 'a=#hex,b=#hex', a JSON with a palette block, or JOB.yaml")
    p.add_argument("--expect", required=True); p.add_argument("--job", default="")
    p.set_defaults(fn=cmd_add)

    p = sub.add_parser("from-screenshot", help="circled screenshot -> fixture stubs")
    p.add_argument("shot"); p.add_argument("--model", required=True); p.add_argument("--palette")
    p.add_argument("--ref", help="the image that was sent (the screenshot is a crop of it)")
    p.add_argument("--ref-cam"); p.add_argument("--view", **vw)
    p.add_argument("--circles", required=True); p.add_argument("--round", type=int, default=0)
    p.add_argument("--names", help="colour names when circles.json has no palette block: 'skin,black,white' in the label order of --palette, 'a=#hex,b=#hex', a JSON with a palette block, or JOB.yaml")
    p.add_argument("--prefix", default="c"); p.add_argument("--job", default="")
    p.add_argument("--split-loops", action="store_true", help="old behaviour: one fixture per tiled circle")
    p.set_defaults(fn=cmd_shot)

    p = sub.add_parser("check", help="every fixture on the exported file(s)")
    p.add_argument("models", nargs="+"); p.add_argument("--circles", required=True)
    p.add_argument("--palette", help="for .npz models: hex list in label order, or palette.json")
    p.add_argument("--names", help="colour names when circles.json has no palette block: 'skin,black,white' in the label order of --palette, 'a=#hex,b=#hex', a JSON with a palette block, or JOB.yaml")
    p.add_argument("--report")
    p.set_defaults(fn=cmd_check)

    p = sub.add_parser("readback", help="3MF paint == npz labels, triangle for triangle")
    p.add_argument("model"); p.add_argument("--npz", required=True); p.add_argument("--to-slot")
    p.set_defaults(fn=cmd_readback)

    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
