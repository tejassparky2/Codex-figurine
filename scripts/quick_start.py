"""Start a Pixar colour job with the tools that worked on 2026-12-17 (recipe: docs/QUICK_PIXAR_RECIPE.md).

    python scripts/quick_start.py NEW_JOB                      (default: the fast method, docs/FAST_COLOUR_METHOD.md)
    python scripts/quick_start.py NEW_JOB --from couple|solo|group   (the older kits)

Copies color_r1/tools + prompts.json of the proven job into projects/NEW_JOB/color_r1, puts the new job name in, and lists
every place that still holds numbers of the OLD model.  Never overwrites a file.
"""
import argparse, re, shutil
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "projects"
FAST = """S=projects/JOBNAME/color_r1; PAL="$(cat $S/pal.txt)"; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe        (docs/FAST_COLOUR_METHOD.md)
$PY scripts/auto/tex_cut.py projects/JOBNAME/intake/mesh.npz $S/work/a1.npz $S/colours.json            # body, 20 s
$PY $S/look.py $S/work/a1.npz $S/work/a1.jpg                                                          # 8 sides
$PY scripts/qa/spot_fix.py sheet $S/work/a1.npz $S/s1 --pal "$PAL" --at name:x,y,z:4:yaw,elev          # then picks.json
$PY scripts/qa/spot_fix.py apply $S/work/a1.npz $S/s1 $S/work/a2.npz --pal "$PAL" --keep 0.002 --pin .14
$PY scripts/auto/eye_cut.py $S/work/a2.npz $S/eyes $S/eyes.json $S/work/a3.npz --pal "$PAL"            # comb first: lash_membrane.py
$PY scripts/qa/auto_review.py $S/work/a3.npz $S/ar --pal "$PAL" --top 72                               # look at EVERY sheet, fix
$PY scripts/auto/edge_finish.py $S/work/a4.npz $S/work/final.npz --pal "$PAL"                          # never skip
$PY scripts/colour_pics.py $S/work/final.npz $S/pic --pal "$PAL" --art projects/JOBNAME/approved/X.png --face "Face:0,0:x,y,z:20"
"""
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
    ap.add_argument("job"); ap.add_argument("--from", dest="kit", choices=["fast", *KIT], default="fast"); a = ap.parse_args()
    if not re.fullmatch(r"[a-z0-9_]{3,60}", a.job):
        ap.error("job name: small letters, digits and _ only")
    chk = P / a.job / "model_check.json"                    # owner 2026-12-23: hands, arms and the back are checked on the Tripo model itself, before any colour work
    import sys; sys.path.insert(0, str(Path(__file__).resolve().parent / "qa")); from model_look import open_lines
    bad = open_lines(chk) if chk.exists() else ["no model_check.json yet"]
    if bad and not (P / a.job / "color_r1").exists():
        raise SystemExit("STOP: check the Tripo model first (arms, hands, back).\n  python scripts/qa/model_look.py projects/%s/intake/mesh.npz projects/%s/look.jpg --check %s --people NAME,NAME\n  then --shot close-ups of every hand, fill in the list.  Something missing = ask the owner for a new Tripo run with FRONT + BACK pictures.\nOPEN:\n  %s" % (a.job, a.job, chk, "\n  ".join(bad)))
    if a.kit == "fast":                                     # the default since 2026-12-22: no per-job scripts
        d = P / a.job / "color_r1"; (d / "work").mkdir(parents=True, exist_ok=True); src = P / "saint_naga_order52" / "color_r1"
        for n, t in (("look.py", (src / "look.py").read_text(encoding="utf-8")), ("pal.txt", "skin=#DEA485,black=#0E0E10,white=#FFFFFF"), ("colours.json", '{"skin": [[67, 26, 53]], "black": [[12, 0, 0]], "white": [[92, 2, 8]]}'), ("GO.sh", FAST.replace("JOBNAME", a.job))):
            if (d / n).exists(): print("kept (already there)", n)
            else: (d / n).write_text(t, encoding="utf-8", newline="\n"); print("made", d / n)
        print("\nMeasure the texture colours into colours.json, the spool colours into pal.txt, then follow GO.sh line by line:\n\n" + FAST.replace("JOBNAME", a.job)); return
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
