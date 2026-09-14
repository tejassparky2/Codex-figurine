#!/usr/bin/env python3
"""Live end-to-end test driver -- runs the document's Section 11 block verbatim.

    python3 scripts/live_test.py --stage 12      # Stages 1-2, stops at the gate
    python3 scripts/live_test.py --stage 3456    # Stages 3-6 (SPENDS CREDITS)

Each step is executed through the real CLI with the exact flags the pipeline
specification gives, so this exercises the shipped scripts rather than some
parallel code path.  Everything is echoed to the console AND to
projects/<slug>/live_log.txt.

Stage 1-2 costs cents.  Stage 3+ spends Tripo credits and must not run until a
human has approved a specific render -- the driver refuses to start stage 3
unless projects/<slug>/approved/ contains at least one image.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PY = sys.executable


class Tee:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.f = open(path, "a", encoding="utf-8", errors="replace")

    def write(self, s):
        sys.__stdout__.write(s)
        sys.__stdout__.flush()
        self.f.write(s)
        self.f.flush()

    def flush(self):
        sys.__stdout__.flush()
        self.f.flush()


def run(args, label):
    print(f"\n{'='*72}\n$ {' '.join(str(a) for a in args)}\n{'='*72}")
    t0 = time.time()
    p = subprocess.run([PY, *[str(a) for a in args]], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    out = (p.stdout or "") + (p.stderr or "")
    print(out.rstrip())
    dt = time.time() - t0
    status = "OK" if p.returncode == 0 else f"EXIT {p.returncode}"
    print(f"--- {label}: {status} in {dt:.1f}s")
    return p.returncode == 0


def stage12(slug: str, quality: str, variants: int, do_group: bool):
    proj = ROOT / "projects" / slug
    inp = proj / "input"
    inp.mkdir(parents=True, exist_ok=True)

    ok = True
    existing = [f for f in inp.iterdir()
                if f.is_file() and f.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}]
    if existing:
        print(f"using {len(existing)} photo(s) already in {inp}:")
        for f in existing:
            print(f"  {f.name}")
    else:
        print(f"no photo in {inp} -- generating a synthetic one for the test")
        ok &= run(["scripts/make_demo_photo.py", inp, "-q", quality], "demo photo")

    # Optional: exercise extract_people.py on a generated group photo.
    if do_group:
        gdir = proj / "group_src"
        ok &= run(["scripts/make_demo_photo.py", gdir, "--group", "-q", quality],
                  "demo group photo")
        ok &= run(["scripts/extract_people.py", gdir,
                   "-o", proj / "extracted"], "extract_people")

    # --- the Section 11 block, verbatim ---------------------------------
    ok &= run(["scripts/remove_bg.py", inp, "-o", proj / "nobg"], "remove_bg")
    ok &= run(["scripts/generate_render.py", proj / "nobg",
               "-o", proj / "renders",
               "-s", "pixar", "-q", quality, "-v", str(variants)], "pixar render")
    ok &= run(["scripts/generate_render.py", proj / "renders",
               "-o", proj / "renders_fixed",
               "-s", "proportion_fix", "-q", quality], "proportion fix")
    ok &= run(["scripts/make_review_pdf.py", proj / "nobg", proj / "renders_fixed",
               "-o", proj / "review.pdf",
               "--source-dir", inp,
               "--title", "Pixar-Style Figurine Render - Review"], "review pdf")

    print(f"\n{'#'*72}")
    print("#  STAGES 1-2 COMPLETE -- APPROVAL GATE")
    print(f"#  review PDF : {proj / 'review.pdf'}")
    print(f"#  renders    : {proj / 'renders_fixed'}")
    print("#")
    print("#  Nothing below this line runs until a human approves a render.")
    print(f"#  Copy the chosen file into {proj / 'approved'} then run:")
    print(f"#    python scripts/live_test.py --stage 3456 --slug {slug}")
    print(f"{'#'*72}")
    return ok


def stage3456(slug: str, height: float, palette: str, do_split: bool,
              do_block: bool):
    proj = ROOT / "projects" / slug
    approved = proj / "approved"
    imgs = [f for f in approved.iterdir()
            if f.is_file() and f.suffix.lower() in {".png", ".jpg", ".jpeg"}] \
        if approved.is_dir() else []
    if not imgs:
        print(f"\nREFUSING TO SPEND CREDITS.\n"
              f"  {approved} is empty or missing.\n"
              f"  The approval gate is not a formality: Stage 3 costs ~35 Tripo\n"
              f"  credits per model. Copy the approved render in first.")
        return False

    img = imgs[0]
    models = proj / "models"
    stem = img.stem
    print(f"approved render: {img.name}  ->  {models}")

    ok = True
    ok &= run(["scripts/gen_textured_for_color.py", img, models], "tripo generate")

    glb = models / f"{stem}_textured.glb"
    geo = models / f"{stem}_geometry.3mf"
    colored = models / f"{stem}_colored.3mf"
    views = models / f"{stem}_views.png"

    ok &= run(["scripts/colorize_3mf.py", glb,
               "--geometry", geo, "-o", colored,
               "--palette", palette, "--height", str(height), "--obj",
               "--black-chroma", "8",
               "--color-space", "lab", "--luma-weight", "0.35"], "colorize")
    ok &= run(["scripts/render_3mf.py", colored, "-o", views], "render views")
    ok &= run(["scripts/verify_3mf.py", colored], "verify")

    if do_block:
        seg = models / "seg"
        ok &= run(["scripts/segment_paint_3mf.py", glb,
                   "--geometry", geo,
                   "-o", seg / f"{stem}_blockcolor.3mf",
                   "--palette", palette, "--height", str(height),
                   "--granularity", "detailed", "--mixed-frac", "0.95",
                   "--black-chroma", "8", "--color-space", "lab",
                   "--luma-weight", "0.35", "--obj",
                   "--parts-map", seg / f"{stem}_parts_map.3mf"], "block colour")

    if do_split:
        painted = models / f"{stem}_painted.3mf"
        ok &= run(["scripts/colorgroup_to_painted.py", colored, "-o", painted],
                  "to bambu project")
        ok &= run(["scripts/split_painted_3mf.py", painted,
                   "-o", models / "split"], "split pass 1")
        print("\n  Split pass 1 done. Read the part z-ranges above, choose the\n"
              "  grouping, then run pass 2 with --group/--sweep (it is free).")

    print(f"\n{'#'*72}")
    print("#  DELIVERABLES")
    for p in sorted(models.rglob("*")):
        if p.is_file() and p.suffix.lower() in {".3mf", ".obj", ".mtl", ".png", ".glb"}:
            print(f"#    {p.relative_to(ROOT)}  ({p.stat().st_size/1e6:.2f} MB)")
    print(f"{'#'*72}")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stage", default="12", choices=["12", "3456"])
    ap.add_argument("--slug", default="livetest")
    ap.add_argument("-q", "--quality", default="medium",
                    choices=["low", "medium", "high"])
    ap.add_argument("-v", "--variants", type=int, default=2)
    ap.add_argument("--group", action="store_true",
                    help="also exercise extract_people.py on a generated group photo")
    ap.add_argument("--height", type=float, default=120.0)
    ap.add_argument("--palette",
                    default="#1B3C9E,#B81E1E,#D9A128,#E8B98F,#14100E")
    ap.add_argument("--block", action="store_true",
                    help="also run the 40-credit block-colour path")
    ap.add_argument("--split", action="store_true",
                    help="also run the split pass 1 (30-40 credits)")
    a = ap.parse_args(argv)

    proj = ROOT / "projects" / a.slug
    sys.stdout = Tee(proj / "live_log.txt")

    print(f"\n{'='*72}")
    print(f"figurines live test -- stage {a.stage} -- slug {a.slug}")
    print(f"python {sys.version.split()[0]}  at  {PY}")
    print(f"cwd {ROOT}")
    print(f"{'='*72}")

    env_file = ROOT / ".env"
    print(f".env present: {env_file.exists()}")

    if a.stage == "12":
        ok = stage12(a.slug, a.quality, a.variants, a.group)
    else:
        ok = stage3456(a.slug, a.height, a.palette, a.split, a.block)

    print(f"\nlog written to {proj / 'live_log.txt'}")
    print("RESULT:", "ALL STEPS OK" if ok else "ONE OR MORE STEPS FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
