"""Start a Pixar colour job with the tools that worked on 2026-12-17 (recipe: docs/QUICK_PIXAR_RECIPE.md).

    python scripts/quick_start.py NEW_JOB [--from couple|solo|group]

Copies color_r1/tools + prompts.json of the proven job into projects/NEW_JOB/color_r1, puts the new job name in, and lists
every place that still holds numbers of the OLD model.  Never overwrites a file.
"""
import argparse, re, shutil
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "projects"
KIT = {"couple": "beach_couple_wave", "solo": "martial_girl_kick", "group": "family_four_heart"}
TODO = [("common.py", "labels N, colours H, PAL, head positions HD"), ("heads.py", "SEED: iris, iris, mouth of each head (x, z in mm, from look0)"),
        ("hf.py", "head frame: origin between the eyes, right, up"), ("frame.py", "seed points of the eyes and the mouth"),
        ("f_face.py", "eye openings, irises, lash widths, lash tips, teeth, zone: read off the 1 mm grid (fgrid / gridzoom)"),
        ("f2_design.py", "eye / brow outlines per head"), ("k1_hair_brows.py", "hair fold + brow outlines per head"), ("k2_fix.py", "outlines per head"),
        ("b1_body.py", "job rules (hem, zones per person)"), ("c_fix.py", "boxes in mm round brows, lashes, teeth, hem"), ("d_lash.py", "which head"),
        ("sheet.py", "camera list"), ("look0.py", "hand / foot / face positions"), ("hv.py", "hand position"), ("leak.sh", "palette + close-up list"), ("hero.sh", "nothing: our own engine, palette from common.py H"), ("run_r1.sh", "head names; take out steps this model does not need"), ("run_tail.sh", "take out steps this model does not need"), ("a0_thumb.py", "ONLY for an extra finger on that model: delete if not needed"), ("n_stud.py", "ONLY for a nose stud: delete if not needed"), ("b_tail.py", "ONLY for the ponytail fold: delete if not needed"), ("g1_strap.py", "ONLY for the bag strap: delete if not needed")]


# owner 2026-12-18: pictures with our own engine (1-2 s each), never Blender (1-3.5 min each).  The kits' own hero.sh still
# called Blender, so every new job copied 4-5 min of waiting a round; this one replaces it.
HERO = """# studio pictures, 4 sides with our own engine (scripts/quick_render.py, 1-2 s a picture).  hero.sh RR [palette hex list] [out name]   (run from color_r1)
# palette default = H in tools/common.py (preview colours); add --fast to the quick_render line ONLY for your own working checks
RR=${1:-r1}; OUT=${3:-figure}; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/JOBNAME; mkdir -p $J/renders/$RR
PAL=${2:-$(cd tools && $PY -c "from common import H; print(','.join(H))")}
HERO_SHOTS=${HERO_SHOTS:-}
$PY $R/scripts/quick_render.py $J/renders/$RR/$OUT $J/color_r1/work/final_$RR.npz --pal "$PAL" $HERO_SHOTS
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("job"); ap.add_argument("--from", dest="kit", choices=KIT, default="couple"); a = ap.parse_args()
    if not re.fullmatch(r"[a-z0-9_]{3,60}", a.job):
        ap.error("job name: small letters, digits and _ only")
    old = KIT[a.kit]; src = P / old / "color_r1"; dst = P / a.job / "color_r1"
    if a.job == old:
        ap.error("that is the kit itself")
    (dst / "tools").mkdir(parents=True, exist_ok=True); (dst / "work").mkdir(exist_ok=True); n = 0
    files = [f for f in sorted((src / "tools").iterdir()) if f.suffix in (".py", ".sh")] + [f for f in (src / "prompts.json",) if f.exists()]
    for f in files:
        g = dst / f.relative_to(src)
        if g.exists():
            print("kept (already there)", g.name); continue
        txt = HERO.replace("JOBNAME", a.job) if f.name == "hero.sh" else f.read_text(encoding="utf-8").replace(old, a.job)
        g.write_text(txt, encoding="utf-8", newline="\n"); n += 1
    print(f"{n} files from {old} -> {dst}\n\nCHANGE THESE FOR THE NEW MODEL (they still hold the old model's numbers):")
    for name, what in TODO:
        if (dst / "tools" / name).exists():
            print(f"  tools/{name:18s} {what}")
    if (dst / "prompts.json").exists():
        print("  prompts.json             same names as N in common.py")


if __name__ == "__main__":
    main()
