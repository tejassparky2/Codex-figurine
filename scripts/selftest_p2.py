#!/usr/bin/env python3
"""Offline checks for the P2 tools. No keys, no network, no credits.

    python scripts/selftest_p2.py

`selftest.py` covers the P1 pipeline and is left alone. Nothing covered P2 --
paint_exact, palette_from_input, recolor_slots, optimize_toolchanges, styles --
which meant any change to glbread or meshutil could break the whole colour path
silently. These are the checks that would have caught the bugs actually hit
while building it:

  * the UV V-flip that produced a chaotic patchwork (glTF origin is TOP-LEFT)
  * relabelling that moved faces between slots instead of only renaming them
  * a threshold in FACES behaving differently on meshes of different density
  * a repair that added geometry without re-running the checks before it
  * a "realistic" style that quietly kept the enlarge-the-head pass
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PY = sys.executable

OK, BAD = 0, 0


def check(name, cond, detail=""):
    global OK, BAD
    if cond:
        OK += 1
        print(f"  ok    {name}" + (f"   {detail}" if detail else ""))
    else:
        BAD += 1
        print(f"  FAIL  {name}" + (f"   {detail}" if detail else ""))
    return bool(cond)


def run(args):
    return subprocess.run([str(a) for a in args], capture_output=True,
                          text=True)


def face_labels(path):
    from mesh3mf import read_3mf
    tm = read_3mf(path)
    return (np.asarray(tm.mesh.face_color_index),
            [h[:7].upper() for h in tm.colorgroup],
            tm)


def main():
    import make_test_fixture
    import meshutil

    work = Path(tempfile.mkdtemp(prefix="figurines-p2-"))
    print(f"workspace {work}\n")

    print("fixture")
    make_test_fixture.build(work)
    glb = work / "fixture_textured.glb"
    geo = work / "fixture_geometry.3mf"
    check("fixture files exist", glb.exists() and geo.exists())
    if not (glb.exists() and geo.exists()):
        return 1

    PAL = "#1E1611,#B81E1E,#B594C4,#E8A878,#F2F0EA"
    npal = len(PAL.split(","))

    print("\npaint_exact")
    out = work / "p.3mf"
    r = run([PY, HERE / "paint_exact.py", glb, "--geometry", geo,
             "-o", out, "--palette", PAL, "--height", 120, "-k", 16])
    check("paint_exact runs", r.returncode == 0, (r.stderr or "")[-120:])
    if out.exists():
        lab, pal, tm = face_labels(out)
        check("palette written verbatim", pal == PAL.upper().split(","))
        check("every face has a label", len(lab) == len(tm.mesh.triangles),
              f"{len(lab):,} faces")
        check("labels are in range",
              int(lab.min()) >= 0 and int(lab.max()) < npal)
        check("more than one colour is used", len(set(lab.tolist())) > 1,
              f"{len(set(lab.tolist()))} of {npal} slots used")

    # The UV-flip bug produced a chaotic patchwork: neighbouring faces landing
    # on unrelated charts of the atlas. A correct sampling gives large coherent
    # regions, so the count of boundary edges stays a small fraction of edges.
    if out.exists():
        f = np.asarray(tm.mesh.triangles, np.int64)
        adj = meshutil.face_adjacency(f)
        frac = float((lab[adj[:, 0]] != lab[adj[:, 1]]).mean())
        check("regions are coherent, not a patchwork", frac < 0.25,
              f"{100*frac:.1f}% of edges are colour boundaries")

    print("\npaint_exact: determinism and adaptive sampling")
    out2 = work / "p2.3mf"
    run([PY, HERE / "paint_exact.py", glb, "--geometry", geo, "-o", out2,
         "--palette", PAL, "--height", 120, "-k", 16])
    if out.exists() and out2.exists():
        l1, _, _ = face_labels(out)
        l2, _, _ = face_labels(out2)
        check("same input gives the same output", np.array_equal(l1, l2))

    outf = work / "pf.3mf"
    run([PY, HERE / "paint_exact.py", glb, "--geometry", geo, "-o", outf,
         "--palette", PAL, "--height", 120, "-k", 16, "--probe", 16])
    if out.exists() and outf.exists():
        l1, _, _ = face_labels(out)
        l3, _, _ = face_labels(outf)
        d = float((l1 != l3).mean())
        check("adaptive tracks the full budget", d < 0.05,
              f"{100*d:.2f}% of faces differ")

    # ---- exact rasterisation --------------------------------------------
    # The bug this catches: the rasteriser assigns each texel to the nearest
    # face of the WATERTIGHT mesh, but a second KD-tree in the same file
    # indexes the COLOUR mesh. Both meshes have the same face count and a
    # different order, so using the wrong tree scatters every texel onto an
    # unrelated face. It does not crash -- it produces a chaotic patchwork.
    ex1 = work / "ex1.3mf"
    r = run([PY, HERE / "paint_exact.py", glb, "--geometry", geo, "-o", ex1,
             "--palette", PAL, "--height", 120, "--exact"])
    check("exact mode runs", r.returncode == 0, (r.stderr or "")[-160:])
    check("exact mode reports the texels it used",
          "texels used" in (r.stdout or ""),
          [l.strip() for l in (r.stdout or "").splitlines()
           if "texels used" in l][:1])
    if ex1.exists():
        le, _pe, tme = face_labels(ex1)
        fe = np.asarray(tme.mesh.triangles, np.int64)
        adje = meshutil.face_adjacency(fe)
        fr = float((le[adje[:, 0]] != le[adje[:, 1]]).mean())
        check("exact output is coherent, NOT a patchwork", fr < 0.25,
              f"{100*fr:.1f}% of edges are colour boundaries")
        ls, _ps, _ts = face_labels(out)
        agree = float((le == ls).mean())
        check("exact agrees with sampling on the bulk", agree > 0.80,
              f"{100*agree:.1f}% of faces match the sampled run")
        ex2 = work / "ex2.3mf"
        run([PY, HERE / "paint_exact.py", glb, "--geometry", geo, "-o", ex2,
             "--palette", PAL, "--height", 120, "--exact"])
        if ex2.exists():
            check("exact mode is DETERMINISTIC",
                  np.array_equal(le, face_labels(ex2)[0]),
                  "no sampling, so two runs must be identical")


    print("\nrecolor_slots")
    NEW = "#111111,#222222,#333333,#444444,#555555"
    rec = work / "r.3mf"
    r = run([PY, HERE / "recolor_slots.py", out, "-o", rec, "--palette", NEW])
    check("recolor runs", r.returncode == 0, (r.stderr or "")[-120:])
    if rec.exists():
        l1, _, _ = face_labels(out)
        l2, pal2, _ = face_labels(rec)
        check("NO face moves between slots", np.array_equal(l1, l2),
              "relabelling must not repaint")
        check("the palette is replaced", pal2 == NEW.upper().split(","))
    r = run([PY, HERE / "recolor_slots.py", out, "-o", work / "bad.3mf",
             "--palette", "#111111,#222222"])
    check("a wrong-length palette is refused", r.returncode != 0)

    print("\noptimize_toolchanges")
    opt = work / "o.3mf"
    r = run([PY, HERE / "optimize_toolchanges.py", out, "-o", opt,
             "--layer-height", 0.1])
    check("optimizer runs", r.returncode == 0, (r.stderr or "")[-120:])
    txt = r.stdout or ""
    check("it derives face thresholds from AREA", "mean face" in txt,
          "a face count is not portable between meshes")
    if opt.exists():
        l1, _, _ = face_labels(out)
        l2, _, _ = face_labels(opt)
        moved = float((l1 != l2).mean())
        check("it changes only a sliver of the surface", moved < 0.05,
              f"{100*moved:.2f}% of faces")
        check("the palette is untouched",
              face_labels(opt)[1] == face_labels(out)[1])
    # a protected slot must come through completely untouched
    keep = face_labels(out)[1][0]
    optp = work / "op.3mf"
    run([PY, HERE / "optimize_toolchanges.py", out, "-o", optp,
         "--protect", keep])
    if optp.exists():
        l1, _, _ = face_labels(out)
        l2, _, _ = face_labels(optp)
        check("--protect keeps every face of that slot",
              int(((l1 == 0) & (l2 != 0)).sum()) == 0)

    # The block above may be a no-op on a coarse fixture. Force real work so
    # the mechanism itself is exercised, not just its early return.
    optw = work / "ow.3mf"
    r = run([PY, HERE / "optimize_toolchanges.py", out, "-o", optw,
             "--layer-height", 0.1, "--min-area", 100.0, "--keep-area", 0.0])
    check("optimizer writes output when it HAS work", optw.exists(),
          (r.stderr or "")[-120:])
    if optw.exists():
        lw, palw, _ = face_labels(optw)
        l0, pal0, _ = face_labels(out)
        moved = float((lw != l0).mean())
        check("a high threshold actually changes faces", moved > 0,
              f"{100*moved:.2f}% of faces")
        check("even then it changes only a sliver", moved < 0.05,
              f"{100*moved:.2f}% of faces")
        check("the palette survives the optimizer", palw == pal0)
        tcl = [l.strip() for l in (r.stdout or "").splitlines()
               if "toolchanges" in l]
        check("it reports the toolchange saving", bool(tcl),
              tcl[0] if tcl else "")

    print("\nrepair_3mf on P2 output")
    rep = work / "rep.3mf"
    r = run([PY, HERE / "repair_3mf.py", out, "-o", rep])
    check("repair runs", r.returncode == 0, (r.stderr or "")[-120:])
    if rep.exists():
        from mesh3mf import read_3mf
        m = read_3mf(rep).mesh
        f = np.asarray(m.triangles, np.int64)
        e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
        _u, c = np.unique(np.sort(e, axis=1), axis=0, return_counts=True)
        check("no non-manifold edges remain", int((c > 2).sum()) == 0)
        # winding: two faces sharing an edge must traverse it oppositely
        fwd = e[:, 0] < e[:, 1]
        key = np.sort(e, axis=1)
        _uu, inv = np.unique(key, axis=0, return_inverse=True)
        o = np.argsort(inv, kind="stable")
        inv_s, fwd_s = inv[o], fwd[o]
        st = np.searchsorted(inv_s, np.arange(inv_s[-1] + 1), side="left")
        en = np.searchsorted(inv_s, np.arange(inv_s[-1] + 1), side="right")
        pr = (en - st) == 2
        bad = int((fwd_s[st[pr]] == fwd_s[st[pr] + 1]).sum())
        check("winding is consistent everywhere", bad == 0,
              f"{bad} inconsistent edge(s)")
        lr, _, _ = face_labels(rep)
        check("repair keeps a colour for every face",
              len(lr) == len(np.asarray(m.triangles)))

    print("\nverify_3mf accepts the result")
    r = run([PY, HERE / "verify_3mf.py", rep])
    check("verify passes", "=> passed" in (r.stdout or ""))

    print("\nstyles")
    import styles
    check("all four looks exist",
          set(styles.STYLES) == {"pixar", "realistic", "statue", "funky"})
    st = styles.get("statue")
    check("statue is a BUST, not a full figure",
          "PORTRAIT BUST" in st["extra"])
    check("statue does not enlarge the head", st["proportion"] is None)
    check("statue keeps natural eyes",
          "NATURAL, REALISTIC size" in st["extra"])
    check("statue keeps natural eyes in the SECOND pass too",
          "NATURAL" in styles.keep_prompt("statue").upper(),
          "testing the name rather than the style let this slip once")
    for k in styles.STYLES:
        tpl = styles.paint_template(k)
        check(f"{k} has a painting template",
              set(tpl) >= {"slots", "smooth", "despeckle", "min_area",
                           "keep_area", "opens", "why"})
    check("looks with natural proportions do NOT open the dark slot",
          all(styles.paint_template(k)["opens"]["dark"] is None
              for k in ("realistic", "statue")),
          "a 0.7 mm open erases a 1 mm eyebrow")
    check("detect_style reads the look out of a model name",
          styles.detect_style("pushpa_realistic") == "realistic"
          and styles.detect_style("x_statue_v2") == "statue"
          and styles.detect_style("nothing") is None)
    rs = styles.get("realistic")
    check("realistic does NOT enlarge the head", rs["proportion"] is None,
          "that pass exists to make the head ~40% of frame")
    check("realistic FORBIDS enlarged eyes, not merely omits it",
          "do NOT enlarge" in rs["extra"] or "NATURAL, REALISTIC size"
          in rs["extra"])
    for k in ("pixar", "funky"):
        check(f"{k} asks for oversized eyes",
              "oversized" in styles.STYLES[k]["extra"])
    check("realistic's second pass keeps natural eyes",
          "NATURAL" in styles.keep_prompt("realistic").upper())
    check("pixar's second pass defends the big eyes",
          "shrink" in styles.keep_prompt("pixar").lower())
    for k in styles.STYLES:
        check(f"{k} forbids ombre hair", "ombre" in styles.STYLES[k]["extra"])

    print("")
    print("house rules present in every look")
    for k in styles.STYLES:
        e = styles.STYLES[k]["extra"]
        check(f"{k}: hair is FULL BLACK", "FULL BLACK" in e)
        check(f"{k}: clothing is FLAT SOLID COLOUR", "FLAT SOLID COLOUR" in e)
        check(f"{k}: brows are the same black as the hair",
              "SAME FULL BLACK" in e)
        check(f"{k}: eyes are a crisp graphic shape",
              "crisp and readable" in e)
        check(f"{k}: iris is BLACK, never brown",
              "never brown" in e,
              "a brown iris quantises into the skin slot")
        check(f"{k}: all jewellery is ONE flat gold",
              "ONE FLAT DEEP ANTIQUE GOLD" in e
              and "SAME gold as the garment border" in e,
              "so jewels and border share one filament")
        check(f"{k}: that gold must contrast with skin",
              "CLEARLY DARKER AND MUCH MORE SATURATED THAN THE SKIN" in e,
              "same tone as skin -> same filament -> jewellery vanishes")
        check(f"{k}: the border is a plain line, no motifs",
              "PLAIN SOLID LINE" in e and "NO woven motifs" in e,
              "pattern finer than the nozzle prints as noise")
        check(f"{k}: asks for a printed statue, not a digital render",
              "PHYSICAL 3D-PRINTED PAINTED STATUE" in e
              and "no specular highlights" in e)
        tpl = styles.paint_template(k)
        check(f"{k}: prints its darkest slot as true black",
              tpl.get("hair_black") is True)


    print("\nmillimetre thresholds convert per mesh")
    r = run([PY, HERE / "paint_exact.py", glb, "--geometry", geo,
             "-o", work / "mm.3mf", "--palette", PAL, "--height", 120,
             "-k", 8, "--open-mm", f"{PAL.split(',')[-1]}=1.0"])
    check("--open-mm reports the radius it derived",
          "-> radius" in (r.stdout or ""),
          [l.strip() for l in (r.stdout or "").splitlines()
           if "-> radius" in l][:1])

    print("")
    print("decimation stops at the nozzle, and only before painting")
    r = run([PY, HERE / "decimate_3mf.py", geo, "-o", work / "dec.3mf",
             "--nozzle", 0.4, "--min-faces", 40])
    o = r.stdout or ""
    check("reports the median edge against the bead", "median edge" in o
          and "nozzle" in o, [l.strip() for l in o.splitlines()
                              if "median edge" in l][:1])
    check("derives the target from the nozzle, not a round number",
          "sub-bead target" in o)
    if (work / "dec.3mf").exists():
        import mesh3mf as _m
        a = _m.read_3mf(geo).mesh
        b = _m.read_3mf(work / "dec.3mf").mesh
        check("the decimated mesh has fewer faces",
              len(b.triangles) < len(a.triangles),
              f"{len(a.triangles):,} -> {len(b.triangles):,}")
        check("it never falls below --min-faces",
              len(b.triangles) >= 40, f"{len(b.triangles):,} faces")

    print("")
    print("a painted mesh is never silently decimated")
    r = run([PY, HERE / "decimate_3mf.py", work / "mm.3mf",
             "-o", work / "dec2.3mf", "--min-faces", 40,
             "--max-faces", 4000])
    o = r.stdout or ""
    check("refuses to drop colour without being told",
          "colour is DROPPED" in o or "colour carried across" in o,
          "decimating after painting drags colour boundaries")

    print("")
    print("--from-model guarantees every slot owns surface")
    from PIL import Image as _I
    import numpy as _n
    cols = [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
            for h in PAL.split(",")]
    # blocks of unequal size, so the clusters are genuinely different sizes
    widths = [40, 8, 60, 30, 6]
    bands = [_n.tile(_n.array(c, _n.uint8), (120, w, 1))
             for c, w in zip(cols, widths)]
    art = work / "art.png"
    _I.fromarray(_n.concatenate(bands, axis=1)).save(art)
    r = run([PY, HERE / "palette_from_input.py", art, "--glb", glb,
             "-n", 4, "--from-model"])
    o = r.stdout or ""
    check("--from-model is offered and runs",
          "palette from the MODEL" in o)
    check("it still prints the ART's colours, not the model's bake",
          "--- PRINT palette" in o and "--- ASSIGN palette" in o)
    cov = [float(l.split("% of surface")[0].split()[-1])
           for l in o.splitlines() if "% of surface" in l]
    check("no slot is left owning nothing",
          bool(cov) and min(cov) > 0.0,
          f"smallest slot holds {min(cov):.2f}% of the surface" if cov else "")

    print("")
    print("the warm region is reported, with no false verdict")
    check("warm region is measured and reported",
          "warm region (skin AND gold live here)" in o,
          [l.strip() for l in o.splitlines()
           if "warm region" in l][:1])
    check("it does not pretend to judge the art automatically",
          "GOLD AND SKIN ARE THE SAME COLOUR" not in o,
          "three automatic verdicts were tried and all were wrong")


    print(f"\n{OK} passed, {BAD} failed")
    print(f"\nworkspace kept at {work}")
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
