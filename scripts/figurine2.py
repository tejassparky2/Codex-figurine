#!/usr/bin/env python3
"""P2 menu driver -- art-driven, per-face exact painting.

    python scripts/figurine2.py                  # menu
    python scripts/figurine2.py --job rayaru     # job preselected
    python scripts/figurine2.py --job rayaru --step 1

Four looks -- Pixar, Realistic, Statue, Funky -- each with its own
PAINTING template, because the colour stage is not style-neutral.

P2 differs from P1 (`figurine.py`) in ONE place -- how a face gets its colour --
but that changes what the palette should be, so the whole colour half differs:

    P1  texture -> per VERTEX -> quantise -> face = majority of its 3 corners
        palette clustered from the MODEL surface, area-weighted

    P2  texture -> K samples INSIDE each face -> quantise -> face = area mode
        palette clustered from the ART, saliency-damped, with a coverage check,
        then relabelled so the ART's clean colours are what print

P1 is untouched by this script. Both read the same GLB + geometry pair, so you
can run either on any job and compare (step 4).

Self-contained on purpose: P1 may change, and P2 should not break when it does.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ROOT, IMAGE_EXTS, ensure_dir  # noqa: E402

PY = sys.executable
S = Path(__file__).resolve().parent
PROJECTS = ROOT / "projects"
DEFAULT_HEIGHT = 120.0
DEFAULT_K = 24
# Boundary smoothing. Measured: components 7,382 -> 3,149 and tiny specks
# 6,605 -> 2,493 at lambda 8, without eroding the tilak or the eyes.
SMOOTH = 8
# Rasterise every texel rather than sampling. Slower, deterministic, exact.
EXACT = True
# Toolchange cleanup, in mm2 so it transfers between models. 1.5 keeps a
# bindi (3 mm2) and a sindoor line while removing single-face specks; the
# 5.5 that suited a chibi removed the bindi on a realistic head.
MIN_AREA = 1.5
KEEP_AREA = 1.0


# ---------------------------------------------------------------- console
def say(m=""):
    print(m, flush=True)


def rule(t=""):
    say("\n" + "=" * 72)
    if t:
        say(t)
        say("=" * 72)


def ask(prompt, default=None):
    sfx = f" [{default}]" if default not in (None, "") else ""
    try:
        got = input(f"{prompt}{sfx}: ").strip()
    except EOFError:
        got = ""
    return got or (default if default is not None else "")


def ask_yes(prompt, default=True):
    got = ask(f"{prompt} ({'Y/n' if default else 'y/N'})", "").lower()
    return default if not got else got.startswith("y")


def run(args, why=""):
    rule("$ " + " ".join(str(a) for a in args))
    if why:
        say(why + "\n")
    if subprocess.run([str(a) for a in args]).returncode != 0:
        say("\n!! step FAILED. Nothing after this ran.")
        return False
    return True


def capture(args):
    return subprocess.run([str(a) for a in args], capture_output=True, text=True)


def images_in(d: Path):
    return ([] if not d.is_dir()
            else sorted(p for p in d.iterdir()
                        if p.suffix.lower() in IMAGE_EXTS))


def pick(paths, what, allow_none=False):
    paths = list(paths)
    if not paths:
        return None
    if len(paths) == 1 and not allow_none:
        say(f"  using {what}: {paths[0].name}")
        return paths[0]
    say(f"\n  which {what}?")
    for i, p in enumerate(paths, 1):
        say(f"   {i}) {p.name}")
    got = ask("  number", "1")
    try:
        return paths[int(got) - 1]
    except Exception:
        return paths[0]


# ---------------------------------------------------------------- job
def dirs(job):
    """P2 keeps its own tree so P1 and P2 never overwrite each other.

    The GLB and the watertight geometry stay in models/ -- they are inputs to
    both pipelines and are expensive (Tripo credits), so they are not copied.
    Everything P2 WRITES goes under p2/.
    """
    b = PROJECTS / job
    return {"base": b, "input": b / "input", "approved": b / "approved",
            "models": b / "models",
            "p2": b / "p2",
            "work": b / "p2" / "work",
            "bambu": b / "p2" / "models" / "bambu",
            "snap": b / "p2" / "models" / "snapmaker_u1"}


def pick_job(preset):
    if preset:
        ensure_dir(PROJECTS / preset / "input")
        return preset
    ensure_dir(PROJECTS)
    have = sorted(p.name for p in PROJECTS.iterdir() if p.is_dir())
    if have:
        say("\njobs:")
        for i, n in enumerate(have, 1):
            say(f"   {i}) {n}")
        say("   n) new")
        g = ask("pick a job, or n", "n")
        if g.isdigit() and 1 <= int(g) <= len(have):
            return have[int(g) - 1]
    name = ""
    while not name:
        name = "".join(c for c in ask("new job slug").strip()
                       if c.isalnum() or c in "-_")
    ensure_dir(PROJECTS / name / "input")
    ensure_dir(PROJECTS / name / "models")
    say(f"  -> projects/{name}/ created. Put the art in input/ and the")
    say(f"     <name>_textured.glb + <name>_geometry.3mf in models/.")
    return name


def find_parts(job):
    """The three things P2 needs: art, textured GLB, watertight geometry."""
    d = dirs(job)
    glbs = sorted(d["models"].glob("*_textured.glb"))
    if not glbs:
        say(f"\n  !! no *_textured.glb in {d['models']}")
        say("     Drop a Tripo textured GLB and its matching *_geometry.3mf")
        say("     there. BOTH HALVES MUST COME FROM THE SAME TRIPO TASK, or")
        say("     they do not share a coordinate frame and the fusion is")
        say("     meaningless -- nothing downstream can detect that for you.")
        return None
    glb = pick(glbs, "textured GLB")
    stem = glb.name[: -len("_textured.glb")]
    geo = d["models"] / f"{stem}_geometry.3mf"
    if not geo.exists():
        geo = pick(sorted(d["models"].glob("*_geometry.3mf")), "geometry 3MF")
        if not geo:
            say("  !! no geometry 3MF -- P2 paints the watertight mesh.")
            return None
    cands = images_in(d["approved"]) + images_in(d["input"])
    art = next((q for q in cands if q.stem == stem), None) or \
        (cands[0] if cands else None)
    if art is None:
        say(f"\n  !! no art found in {d['input']} or {d['approved']}")
        say("     P2 takes its palette FROM THE ART. Without it, use step 2")
        say("     and supply a palette yourself.")
    return stem, glb, geo, art, d


# ---------------------------------------------------------------- palette
def art_palette(art, glb, n, extra=()):
    r = capture([PY, S / "palette_from_input.py", art, "--glb", glb,
                 "-n", n, *extra])
    lines = (r.stdout or "").splitlines()
    assign = printed = None
    for i, l in enumerate(lines):
        if l.startswith("--- ASSIGN"):
            assign = lines[i + 1].strip()
        if l.startswith("--- PRINT"):
            printed = lines[i + 1].strip()
    for l in lines:
        if any(k in l for k in ("reserved a", "NOT REPRESENTED", "!!",
                                "every art colour", "mean dE")):
            say("  " + l.strip())
    if not assign:
        say((r.stdout or "")[-400:])
        say((r.stderr or "")[-400:])
    return assign, printed


FORMAT_NOTES = {
    "snap": [
        "Snapmaker U1 / Snapmaker Orca -- and anything else.",
        "",
        "These are STANDARD 3MF files: geometry plus a <m:colorgroup> with one",
        "colour index per triangle. That is the 3MF Materials Extension, which",
        "Bambu Studio, OrcaSlicer and PrusaSlicer all read natively -- the",
        "slicer shows a 'Standard 3mf Import color' dialog and maps each region",
        "to a filament slot you choose.",
        "",
        "The .obj + .mtl beside each 3MF is the last-resort fallback: five plain",
        "materials, no vendor encoding at all. If a slicer shows no colour from",
        "the 3MF, the OBJ still carries the assignment.",
        "",
        "Set the filament colours in slot order, or every region shows the",
        "wrong colour.",
    ],
    "bambu": [
        "Bambu Studio -- USE THE STANDARD 3MF HERE TOO.",
        "",
        "Bambu Studio refuses project settings from a file it did not author:",
        "it says 'The 3mf is not from Bambu Lab, load geometry data and color",
        "data only', DISCARDS the filament palette written into the project,",
        "and skips the colour-mapping dialog. paint_color codes then index",
        "whatever spools happen to be loaded, so the model appears in the",
        "wrong colours entirely.",
        "",
        "The standard 3MF in this folder is the one to open: it triggers the",
        "'Standard 3mf Import color' dialog, where you pick the number of",
        "colours and map each to a filament. That dialog is what you want.",
        "",
        "paint_color_advanced/ holds the Bambu project encoding for",
        "completeness. It is only useful if the palette is already loaded in",
        "the right slot order.",
        "",
        "For reference, the project encoding is: the mesh lives in",
        "3D/Objects/object_1.model, the build items in 3D/3dmodel.model, and the",
        "colour is a per-triangle paint_color attribute with the filament",
        "palette in Metadata/project_settings.config.",
        "",
        "paint_color is Bambu's own encoding. PrusaSlicer and OrcaSlicer use",
        "slic3rpe:mmu_segmentation instead; Orca reads both, but cross-loading a",
        "Bambu project into an Orca fork is where colours are reported lost.",
        "If Snapmaker shows no colour, use the file in snapmaker_u1/ -- that is",
        "the whole reason these are separated.",
        "",
        "trimesh cannot follow the p:path reference into the external object",
        "file, so verify_3mf.py reports its independent check as INCONCLUSIVE",
        "here. That is expected and is not a fault in the file (EXP-028).",
    ],
}


NL = chr(10)


def write_notes(d):
    for key, title in (("snap", "SNAPMAKER U1"), ("bambu", "BAMBU LAB")):
        ensure_dir(d[key])
        lines = [f"# {title}", ""] + FORMAT_NOTES[key] + [""]
        (d[key] / "README.txt").write_text(NL.join(lines) + NL,
                                           encoding="utf-8")


def thin_geometry(geo, d):
    """Decimate the geometry ONCE, before any colour exists.

    Tripo returns ~1.5 M triangles. Bambu Studio pops "Simplify model" above
    one million, and the mesh is finer than the printer anyway: measured, a
    median edge of 0.183 mm against a 0.4 mm nozzle -- 2.2x finer than the bead
    the machine can lay down. Cutting to where the median edge MEETS the bead
    took the statue to 311,814 faces, and the painted result matched the full
    mesh to within 0.08 percentage points on every one of five slots.

    It happens BEFORE painting on purpose. Decimating a painted mesh drags
    colour boundaries by up to one edge length, which is the very leak this
    pipeline exists to remove (EXP-052).
    """
    thin = d["work"] / (Path(geo).stem + "_thin.3mf")
    ok = d["work"] / (Path(geo).stem + "_thin_ok.3mf")
    if ok.exists():
        say(f"  geometry already thinned: {ok.name}")
        return ok
    ensure_dir(d["work"])
    if not run([PY, S / "decimate_3mf.py", geo, "-o", thin],
               "thin the mesh to the nozzle, so the slicer stops asking"):
        say("  !! could not thin; painting the full mesh instead")
        return geo
    if not run([PY, S / "repair_3mf.py", thin, "-o", ok],
               "re-close the thinned mesh"):
        return geo
    return ok


def paint(stem, glb, geo, d, assign, printed, n, tag, height, K, opens,
          tpl):
    ensure_dir(d["work"])
    geo = thin_geometry(geo, d)
    out = d["work"] / f"{stem}_p2_{tag}{n}.3mf"
    # EXACT by default: every texel votes once, deterministically. Sampling
    # has an irreducible ~1.25% variance no sample count removes, and the
    # client would rather wait than accept it.
    args = [PY, S / "paint_exact.py", glb, "--geometry", geo, "-o", out,
            "--palette", assign, "--height", height, "-k", K, "--obj",
            "--smooth", tpl["smooth"]]
    if EXACT:
        args.append("--exact")
    for o in opens:
        args += ["--open-mm", o]
    if not run(args, f"{n}-slot copy, {K} texture samples per face"):
        return None
    if printed:
        rel = out.with_name(out.stem + "_art.3mf")
        if run([PY, S / "recolor_slots.py", out, "-o", rel,
                "--palette", printed],
               "relabel slots to the ART's clean colours"):
            out = rel
    # Leak removal belongs in the main flow, not in a step you have to
    # remember. Measured on a realistic figure: red speckle went from 146
    # components (127 of them under 10 faces) to 3 -- lips, bindi and sindoor
    # -- with no specks, and toolchanges fell 24.9%.
    opted = out.with_name(out.stem + "_opt.3mf")
    if run([PY, S / "optimize_toolchanges.py", out, "-o", opted,
            "--min-area", tpl["min_area"], "--keep-area", tpl["keep_area"],
            "--despeckle", tpl["despeckle"]],
           "drop colour that costs a toolchange but contributes nothing"):
        out = opted

    fixed = out.with_name(out.stem + "_final.3mf")
    if run([PY, S / "repair_3mf.py", out, "-o", fixed],
           "winding + non-manifold + hole repair"):
        out = fixed
    # Ship the SAME mesh in both encodings, in separate folders.
    write_notes(d)
    snap = d["snap"] / f"{stem}_{tag}{n}.3mf"
    ensure_dir(d["snap"])
    snap.write_bytes(out.read_bytes())
    # Regenerate the OBJ from the FINAL mesh. The one paint_exact wrote carries
    # the ASSIGN palette -- the model's baked tones used for gathering -- not
    # the art's clean colours, so copying it would ship the wrong colours in
    # the fallback file.
    try:
        import numpy as np
        from mesh3mf import read_3mf as _r, write_obj_mtl as _w
        _tm = _r(snap)
        _m = _tm.mesh
        _w(snap.with_suffix(".obj"), np.asarray(_m.vertices, float),
           np.asarray(_m.triangles, np.int64),
           np.asarray(_m.face_color_index),
           [h[:7] for h in _tm.colorgroup])
        say(f"  -> {snap.with_suffix('.obj').name} (+ .mtl) slicer-agnostic "
            f"fallback, regenerated from the final mesh")
    except Exception as exc:
        say(f"  (could not write the OBJ fallback: {exc})")

    views = snap.with_name(snap.stem + "_views.png")
    run([PY, S / "render_3mf.py", snap, "-o", views],
        "MANDATORY. This is what the slicer shows. Never --preview.")
    run([PY, S / "verify_3mf.py", snap], "MANDATORY structural check")

    # Bambu discards a foreign project's palette and skips the mapping
    # dialog, so the STANDARD 3MF is the right file for Bambu as well. Ship it
    # there too, and keep paint_color beside it as the advanced option.
    ensure_dir(d["bambu"])
    (d["bambu"] / snap.name).write_bytes(snap.read_bytes())
    for ext in (".obj", ".mtl"):
        if snap.with_suffix(ext).exists():
            (d["bambu"] / snap.with_suffix(ext).name).write_bytes(
                snap.with_suffix(ext).read_bytes())
    adv = d["bambu"] / "paint_color_advanced"
    ensure_dir(adv)
    bam = adv / f"{stem}_{tag}{n}_painted.3mf"
    if run([PY, S / "colorgroup_to_painted.py", snap, "-o", bam],
           "same mesh, Bambu paint_color encoding (advanced)"):
        run([PY, S / "verify_3mf.py", bam])
    return snap, views


def default_opens(assign, tpl):
    """Morphological opens for this look, in millimetres.

    A radius in mm is portable across mesh DENSITY but NOT across figure
    STYLE. Measured: 0.7 mm became radius 4 on a realistic figure (0.158 mm
    faces) and erased everything narrower than 1.26 mm -- about the width of an
    eyebrow on a true-proportioned head, so the brows vanished. On a chibi head
    the same setting was harmless, because those brows are three times thicker.
    So the radii live in the per-style template, and Realistic and Statue do
    not open at all.
    """
    p = [h.strip() for h in assign.split(",") if h.strip()]
    if len(p) < 2:
        return []
    out = []
    if tpl["opens"].get("light"):
        out.append(f'{p[-1]}={tpl["opens"]["light"]}')
    if tpl["opens"].get("dark"):
        out.append(f'{p[0]}={tpl["opens"]["dark"]}')
    return out


def step_paint(job, custom=False):
    got = find_parts(job)
    if not got:
        return
    stem, glb, geo, art, d = got
    if art is None and not custom:
        return

    import styles as _st
    key = _st.detect_style(stem)
    if key:
        say(f"  look detected from the model name: {_st.STYLES[key]['label']}")
    else:
        say("")
        say("  which look was this model rendered in?")
        ks = list(_st.STYLES)
        for i, k in enumerate(ks, 1):
            say(f"   {i}) {_st.STYLES[k]['label']}")
        g = ask("  which", "2")
        key = (ks[int(g) - 1] if g.isdigit() and 1 <= int(g) <= len(ks)
               else "realistic")
    tpl = _st.paint_template(key)
    say(f"  painting template: smooth {tpl['smooth']}, despeckle "
        f"{tpl['despeckle']} mm2, min-area {tpl['min_area']} mm2, "
        f"opens {tpl['opens']}")
    say(f"  {tpl['why']}")

    dp, dh = tpl["slots"]
    n_print = int(ask("  slots the printer can do", str(dp)))
    n_hi = int(ask("  slots for the high-fidelity copy", str(dh)))
    height = float(ask("  height mm", str(DEFAULT_HEIGHT)))
    K = int(ask("  texture samples per face (12-24 is the useful range)",
                str(DEFAULT_K)))

    made = []
    for tag, n in (("print", n_print), ("hifi", n_hi)):
        rule(f"P2 {tag.upper()} -- {n} slot(s)")
        if custom:
            assign = ask("  palette (used for BOTH gathering and printing)")
            printed = None
            if not assign:
                say("  nothing given, skipping.")
                continue
        else:
            say(f"  palette from the art: {art.name}")
            assign, printed = art_palette(art, glb, n, tpl.get("pal", ()))
            if not assign:
                continue
        if printed and tpl.get("hair_black"):
            # Print the darkest slot as true black. Hair, brows, lashes and
            # pupils all live there, and a muddy #3C2B25 reads as faded. Only
            # the PRINTED colour changes -- gathering still uses the model's
            # own tone, so no face moves between slots (EXP-032).
            pl = [h.strip() for h in printed.split(",") if h.strip()]
            al = [h.strip() for h in assign.split(",") if h.strip()]
            if pl and len(pl) == len(al):
                import styles as _s2
                lum = [_s2.to_lab_L(h) for h in al]
                di = lum.index(min(lum))
                if pl[di].upper() != "#111111":
                    say(f"  hair_black: printing slot {pl[di]} as #111111 "
                        f"(hair, brows, lashes, pupils)")
                    pl[di] = "#111111"
                    printed = ",".join(pl)

        opens = default_opens(assign, tpl)
        if opens and not ask_yes(f"  also open {' '.join(opens)} (mm)?", True):
            opens = []
        r = paint(stem, glb, geo, d, assign, printed, n, tag, height, K,
                  opens, tpl)
        if r:
            made.append((tag, n, *r))

    rule("P2 DONE")
    for tag, n, out, views in made:
        say(f"  {n:2d} slots  {out.name}")
        say(f"            {'prints as-is' if tag == 'print' else 'map slots to spools yourself'}")
        say(f"            snapmaker_u1/  standard 3MF + OBJ fallback")
        say(f"            bambu/         paint_color project")
        say(f"            views: {views.name}")
    say("\n  Open the views PNGs and compare against the art.")
    say("  Re-run freely -- painting costs nothing and spends no credits.")


def step_analyse(job):
    got = find_parts(job)
    if not got:
        return
    stem, glb, geo, art, d = got
    if art is None:
        return
    n = int(ask("  slots to analyse", "5"))
    rule("ANALYSIS ONLY -- nothing is written")
    run([PY, S / "palette_from_input.py", art, "--glb", glb, "-n", n,
         "--from-model", "--no-mid-dark"],
        "model palette, art print colours, and per-slot coverage")
    say("\n  A colour flagged NOT REPRESENTED is in your art but has almost no")
    say("  surface on the model. That is usually the TEXTURE missing it, not")
    say("  the palette -- check the GLB before changing slots.")


def step_compare(job):
    """Render a P1 file and a P2 file of the same model side by side."""
    d = dirs(job)
    files = sorted(p for p in d["models"].glob("*.3mf")
                   if not p.name.endswith(("_geometry.3mf", "_painted.3mf")))
    if len(files) < 2:
        say("\n  !! need at least two coloured 3MFs in models/ to compare.")
        return
    a = pick(files, "FIRST file (e.g. the P1 output)", allow_none=True)
    b = pick(files, "SECOND file (e.g. the P2 output)", allow_none=True)
    if not a or not b or a == b:
        say("  need two different files.")
        return
    ang = ask("  angle to compare", "180")
    outs = []
    for i, f in enumerate((a, b)):
        o = d["models"] / f"_cmp{i}.png"
        if not run([PY, S / "render_3mf.py", f, "-o", o,
                    "--angles", ang, "--width", 900, "--height", 1100]):
            return
        outs.append(o)
    dest = d["models"] / f"compare_{a.stem}_vs_{b.stem}.png"
    code = (
        "from PIL import Image, ImageDraw;"
        f"ims=[Image.open(r'{outs[0]}'),Image.open(r'{outs[1]}')];"
        "w,h=ims[0].size;box=(int(0.28*w),int(0.08*h),int(0.80*w),int(0.52*h));"
        "cs=[i.crop(box) for i in ims];W,H=cs[0].size;"
        "o=Image.new('RGB',(W*2+16,H+28),(245,245,245));"
        "o.paste(cs[0],(0,28));o.paste(cs[1],(W+16,28));"
        "d=ImageDraw.Draw(o);"
        f"d.text((6,8),r'{a.name}',fill=(0,0,0));"
        f"d.text((W+22,8),r'{b.name}',fill=(0,0,0));"
        f"o.save(r'{dest}')")
    subprocess.run([str(PY), "-c", code])
    for o in outs:
        o.unlink(missing_ok=True)
    say(f"\n  -> {dest}")
    say("  Look at boundaries and small features -- that is where the two")
    say("  methods differ. Flat areas will look identical.")


def step_verify(job):
    d = dirs(job)
    files = sorted(list(d["snap"].glob("*.3mf")) + list(d["bambu"].glob("*.3mf")) +
                   [p for p in d["models"].glob("*.3mf")
                    if not p.name.endswith("_geometry.3mf")])
    f = pick(files, "3MF to check", allow_none=True)
    if not f:
        say("  !! nothing to check.")
        return
    run([PY, S / "render_3mf.py", f, "-o", f.with_name(f.stem + "_views.png")])
    run([PY, S / "verify_3mf.py", f])


def step_bambu(job):
    d = dirs(job)
    files = [p for p in sorted(d["models"].glob("*.3mf"))
             if not p.name.endswith(("_geometry.3mf", "_painted.3mf"))]
    f = pick(files, "coloured 3MF", allow_none=True)
    if not f:
        say("  !! nothing to convert.")
        return
    out = f.with_name(f.stem + "_painted.3mf")
    if run([PY, S / "colorgroup_to_painted.py", f, "-o", out],
           "bare colorgroup 3MF -> Bambu project with paint_color"):
        run([PY, S / "verify_3mf.py", out])
        say("\n  Load filaments in SLOT ORDER as printed above, or every")
        say("  region shows the wrong colour.")


# ---------------------------------------------------------------- style
import os as _os

_ANSI = _os.environ.get("NO_COLOR") is None
def _c(code, t):
    return f"[{code}m{t}[0m" if _ANSI else t


def bold(t):
    return _c("1", t)


def dim(t):
    return _c("2", t)


def cyan(t):
    return _c("36", t)


def yellow(t):
    return _c("33", t)


def green(t):
    return _c("32", t)


def banner(title, sub=""):
    w = 72
    say("")
    say(cyan("+" + "-" * (w - 2) + "+"))
    say(cyan("|") + bold(title.center(w - 2)) + cyan("|"))
    if sub:
        say(cyan("|") + dim(sub.center(w - 2)) + cyan("|"))
    say(cyan("+" + "-" * (w - 2) + "+"))


def style_cards():
    """Show the three looks as cards the client can be walked through."""
    import styles as _st
    keys = list(_st.STYLES)
    banner("CHOOSE A LOOK", "the client picks; each is a different render, not a filter")
    for i, k in enumerate(keys, 1):
        v = _st.STYLES[k]
        prop = v["proportion"] or "true proportions, head NOT enlarged"
        say("")
        say(f"  {yellow(str(i) + ')')} {bold(v['label'])}")
        say(f"      {v['blurb']}")
        nat = "NATURAL, REALISTIC size" in v["extra"]
        say(dim("      eyes: " + ("NATURAL SIZE, true to the photo"
                                  if nat else "oversized, big white sclera")))
        say(dim(f"      pass: {prop}"))
    say("")
    g = ask("  which look", "1")
    if g.isdigit() and 1 <= int(g) <= len(keys):
        return keys[int(g) - 1]
    return g.strip().lower() if g.strip().lower() in _st.STYLES else keys[0]


def step_render(job):
    """Stage 1-2 with a chosen look. Stops at the approval gate."""
    import styles as _st
    d = dirs(job)
    ensure_dir(d["input"])
    photos = images_in(d["input"])
    if not photos:
        say("")
        say(f"  !! no photo in {d['input']}")
        say("     Put one photo per person there and run this again.")
        return
    say("")
    say(f"  {len(photos)} photo(s): " + ", ".join(p.name for p in photos))
    key = style_cards()
    st = _st.get(key)
    say("")
    say(green(f"  -> {st['label']}: {st['blurb']}"))

    nobg = d["base"] / "nobg"
    if not run([PY, S / "remove_bg.py", d["input"], "-o", nobg],
               "background -> white, cropped, padded square"):
        return
    q = ask("  quality low/medium/high", "medium")
    v = ask("  options per person", "2")
    extra = ask("  anything about the clothing or jewellery?", "")
    prompt = st["extra"] + ((" " + extra) if extra else "")

    renders = d["base"] / f"renders_{key}"
    if not run([PY, S / "generate_render.py", nobg, "-o", renders,
                "-s", st["base"], "-q", q, "-v", v, "-e", prompt],
               f"pass 1 -- {st['label']} style render"):
        return

    final = renders
    if st["proportion"]:
        fixed = d["base"] / f"renders_{key}_fixed"
        if not run([PY, S / "generate_render.py", renders, "-o", fixed,
                    "-s", st["proportion"], "-q", q,
                    "-e", _st.keep_prompt(key)],
                   "pass 2 -- proportion, restating the eye rule so it "
                   "cannot be undone"):
            return
        final = fixed
    else:
        say("")
        say("  no proportion pass: Realistic keeps the true head size, which")
        say("  is the whole point of the look.")

    run([PY, S / "make_review_pdf.py", nobg, final,
         "-o", d["base"] / f"review_{key}.pdf", "--source-dir", d["input"],
         "--title", f"Figurine Review - {st['label']} - {job}"])
    banner("APPROVAL GATE", "nothing below this spends 3D credits")
    say(f"  review PDF : review_{key}.pdf")
    say(f"  renders    : {final}")
    say("")
    say("  Send the PDF. When the client picks one, copy that PNG into")
    say(f"     {d['approved']}")
    say("  then build the model and come back to step 1.")


def step_optimize(job):
    """Cut filament changes, which cost print time and cause purge bleed."""
    d = dirs(job)
    files = sorted(list(d["snap"].glob("*.3mf")) +
                   [p for p in d["models"].glob("*.3mf")
                    if not p.name.endswith(("_geometry.3mf", "_painted.3mf"))])
    f = pick(files, "coloured 3MF to optimize", allow_none=True)
    if not f:
        say("  !! nothing to optimize.")
        return
    say("")
    say("A printer changes tools PER LAYER. One stray face of a fifth")
    say("  colour in a layer costs a full load-purge-purge cycle, whether it")
    say("  covers half the layer or one triangle -- and the purge is what")
    say("  bleeds colour into its neighbour.")
    lh = ask("  layer height mm", "0.1")
    mf = ask("  drop a colour holding this many faces or fewer in a layer",
             "100")
    kc = ask("  but never touch a component of at least this many faces"
             " (protects thin vertical features: a tilak, a thread)", "150")
    out = f.with_name(f.stem + "_opt.3mf")
    if not run([PY, S / "optimize_toolchanges.py", f, "-o", out,
                "--layer-height", lh, "--min-faces", mf,
                "--keep-component", kc],
               "fewer toolchanges, for a fraction of a percent of surface"):
        return
    fixed = out.with_name(out.stem + "_final.3mf")
    if run([PY, S / "repair_3mf.py", out, "-o", fixed]):
        out = fixed
    run([PY, S / "render_3mf.py", out, "-o", out.with_name(out.stem + "_views.png")])
    run([PY, S / "verify_3mf.py", out])
    say("")
    say("LOOK at the views before shipping. If a thin feature vanished,")
    say("  raise --keep-component rather than lowering --min-faces.")


def step_build(job):
    """Stage 3 -- the approval gate. SPENDS TRIPO CREDITS."""
    d = dirs(job)
    ensure_dir(d["approved"])
    approved = images_in(d["approved"])
    if not approved:
        banner("REFUSED -- APPROVAL GATE", "no credits will be spent")
        say(f"  {d['approved']} is empty.")
        say("")
        say("  Building the 3D model spends real Tripo credits (~35 a model).")
        say("  Copy the render the CLIENT chose into that folder first -- one")
        say("  file per model. Step 8 writes the candidates and the review PDF.")
        return
    say("")
    for p in approved:
        say(f"  approved: {p.name}")
    ensure_dir(d["models"])

    todo = []
    for img in approved:
        stem = img.stem
        glb = d["models"] / f"{stem}_textured.glb"
        geo = d["models"] / f"{stem}_geometry.3mf"
        if glb.exists() and geo.exists():
            say(f"  {stem}: both halves already on disk -- skipping, free")
        else:
            todo.append(img)
    if not todo:
        say("")
        say("  Nothing to build. Go to step 1 to paint.")
        return

    say("")
    say(yellow(f"  This SPENDS TRIPO CREDITS: about 35 per model, "
               f"{len(todo)} to build."))
    say("  Tripo has no task-listing endpoint, so a task id that never")
    say("  reaches disk is paid for and unrecoverable. The task ids are")
    say("  written to <name>_tasks.json BEFORE polling starts, which is why a")
    say("  killed run costs nothing -- re-run and it resumes the same task.")
    if not ask_yes("  proceed?", False):
        say("  cancelled. Nothing spent.")
        return

    for img in todo:
        run([PY, S / "gen_textured_for_color.py", img, d["models"]],
            "textured GLB (colour) + watertight 3MF (geometry), one task")
    say("")
    say(green("  Built. Step 1 paints it, and that is free -- iterate there."))


MENU = [
    ("1", "Paint from the ART      -> print + hifi copies (free)", step_paint),
    ("2", "Paint with MY palette   -> same, palette you type",
     lambda j: step_paint(j, custom=True)),
    ("3", "Analyse only            -> palette + coverage, writes nothing",
     step_analyse),
    ("4", "Compare two files       -> side-by-side render (P1 vs P2)",
     step_compare),
    ("5", "Verify + render a 3MF", step_verify),
    ("6", "Convert for the slicer  -> Bambu project", step_bambu),
    ("7", "Cut filament changes    -> fewer toolchanges, less purge bleed",
     step_optimize),
    ("8", "Render from a PHOTO     -> pick a look, then the approval gate",
     step_render),
    ("9", "Build the 3D MODEL      -> Tripo, SPENDS ~35 CREDITS per model",
     step_build),
]


def menu(job):
    while True:
        d = dirs(job)
        banner(f"P2   job: {job}", "art-driven, per-face exact painting")
        say(f"  art     : {len(images_in(d['input']) + images_in(d['approved']))}")
        say(f"  models  : {len(list(d['models'].glob('*_textured.glb')))} GLB, "
            f"{len(list(d['models'].glob('*_geometry.3mf')))} geometry")
        say(f"  p2/snapmaker_u1: {len(list(d['snap'].glob('*.3mf')))} file(s)")
        say(f"  p2/bambu       : {len(list(d['bambu'].glob('*.3mf')))} file(s)")
        say("")
        say(dim("  a new job runs 8 -> approve -> 9 -> 1"))
        say("  what do you want to do?")
        for k, label, _ in MENU:
            say(f"   {k}) {label}")
        say("   j) switch job     q) quit")
        g = ask("\n  choice", "q").lower()
        if g in ("q", "quit", "exit"):
            return
        if g == "j":
            job = pick_job(None)
            continue
        for k, _, fn in MENU:
            if g == k:
                try:
                    fn(job)
                except KeyboardInterrupt:
                    say("\n  interrupted.")
                break
        else:
            say("  ?")


def main(argv=None):
    ap = argparse.ArgumentParser(description="P2 driver: art-driven exact paint.")
    ap.add_argument("--job")
    ap.add_argument("--step")
    a = ap.parse_args(argv)
    say("figurines P2 -- art-driven, per-face exact painting")
    say(f"root: {ROOT}")
    job = pick_job(a.job)
    if a.step:
        for k, _, fn in MENU:
            if a.step == k:
                return fn(job)
        say(f"no such step {a.step!r}")
        return
    menu(job)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        say("\nbye.")
