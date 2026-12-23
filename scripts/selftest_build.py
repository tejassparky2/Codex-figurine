#!/usr/bin/env python3
"""Offline tests for the shared builders (scripts/kit.py, pipeline/solecut.py, parts.py, basekit.py) and for
export_paint.py multi-swap plans.  No keys, no network, no customer data.

    python scripts/selftest_build.py            # all groups
    python scripts/selftest_build.py swaps      # one group: soles | split | base | export | swaps | gaps
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import meshops  # noqa: E402
import pause_plan as pp  # noqa: E402

PY = sys.executable
RESULTS = []
GROUPS = {}


def check(name, cond, detail=""):
    RESULTS.append(bool(cond))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))


def run(*args):
    r = subprocess.run([PY, *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout + r.stderr


def sphere(r=20.0, n=64, scale=(1, 1, 1)):
    th = np.linspace(0, np.pi, n + 1)[1:-1]
    ph = np.linspace(0, 2 * np.pi, 2 * n, endpoint=False)
    V = [[0, 0, r]] + [[r * np.sin(t) * np.cos(p), r * np.sin(t) * np.sin(p), r * np.cos(t)] for t in th for p in ph]
    V = np.array(V + [[0, 0, -r]]) * np.array(scale, float)
    m, F = 2 * n, []
    F += [[0, 1 + j, 1 + (j + 1) % m] for j in range(m)]
    for i in range(n - 2):
        a, b = 1 + i * m, 1 + (i + 1) * m
        for j in range(m):
            F += [[a + j, b + j, b + (j + 1) % m], [a + j, b + (j + 1) % m, a + (j + 1) % m]]
    a, last = 1 + (n - 2) * m, len(V) - 1
    F += [[a + j, last, a + (j + 1) % m] for j in range(m)]
    return V, np.array(F)


def column(r=15.0, h=40.0, n=96, rings=160):
    """Closed cylinder standing on z = 0, with `rings` bands of quads so colours can be stacked in height."""
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    zs = np.linspace(0, h, rings + 1)
    V = [[r * np.cos(t), r * np.sin(t), z] for z in zs for t in ang] + [[0, 0, 0], [0, 0, h]]
    F = []
    for i in range(rings):
        a, b = i * n, (i + 1) * n
        for j in range(n):
            F += [[a + j, a + (j + 1) % n, b + (j + 1) % n], [a + j, b + (j + 1) % n, b + j]]
    bot, top = len(V) - 2, len(V) - 1
    F += [[bot, (j + 1) % n, j] for j in range(n)]
    F += [[top, rings * n + j, rings * n + (j + 1) % n] for j in range(n)]
    return np.array(V, float), np.array(F)


JOB = """job: selftest
product: figure_group
style: pixar
height_mm: 40
printer: {heads: 4, nozzle: 0.4, layer: 0.2, tilt_deg: -34.5, allow_upright: true}
palette: {skin: Apricot, black: Black, white: Pure White, blue: Royal Blue, red: Red, silver: Simply Silver}
people:
  - {id: a, objects: {skin: skin, hair: black}}
  - {id: b, objects: {skin: skin, hair: black}}
  - {id: c, objects: {skin: skin, hair: black}}
base: {text: ["Happy 70th", "Birthday"], heart: false}
"""


def test_soles(tmp):
    print("soles")
    from pipeline import solecut as SC
    V, F = sphere(20.0, 96)
    V = V.copy()
    V[:, 2] = np.where(V[:, 2] < 0, V[:, 2] * 0.15, V[:, 2])      # a 3 mm domed sole under a 20 mm body
    V[:, 2] -= V[:, 2].min()
    lab = (V[F].mean(1)[:, 2] > 10).astype(np.int16)
    before = SC.contact(V, F)
    check("domed sole measures as not flat", before["contact_share"] < 0.8, f"{before['contact_share']:.0%} touches")
    np.savez(tmp / "dome.npz", v=V, f=F, l=lab)
    (tmp / "JOB.yaml").write_text(JOB)
    rc, out = run(HERE / "kit.py", "soles", tmp / "JOB.yaml", tmp / "dome.npz", tmp / "flat.npz")
    z = np.load(tmp / "flat.npz")
    rep = json.loads((tmp / "flat.npz.soles.json").read_text())
    check("cut makes the sole flat (>= 80 % contact)", rc == 0 and rep["after"]["contact_share"] >= 0.8,
          f"{rep['before']['contact_share']:.0%} -> {rep['after']['contact_share']:.0%} at {rep['cut_mm']} mm")
    check("cut is at most the owner's 1.5 mm", 0 < rep["cut_mm"] <= 1.5)
    v, f = z["v"], z["f"]
    check("cut mesh is closed, one body, stands on z = 0",
          meshops.open_edge_count(f, len(v)) == 0 and meshops.body_count(f, len(v)) == 1 and abs(v[:, 2].min()) < 1e-9)
    n, area = meshops.face_normals_areas(v, f)
    check("cap faces face down and take the sole colour", bool((n[z["cap"] & (area > 1e-4)][:, 2] < -0.999).all()) and area[z["cap"] & (n[:, 2] > -0.999)].sum() < 1e-3      # empty slivers of the sole fill have no direction
          and bool((z["l"][z["cap"]] == 0).all()), f"{int(z['cap'].sum())} cap faces")
    keep = z["parent"] >= 0
    check("labels carry over through `parent`", bool((z["l"][keep] == lab[z["parent"][keep]]).all()))
    import manifold3d as m3      # a shoe with a heel block, an arch and a hollow heel becomes ONE flat sole (owner 2026-12-19, 2026-12-23)
    shoe = m3.Manifold.cube((10, 26, 8)) - m3.Manifold.cube((12, 6, 1.5)).translate((-1, 9, -.01)) - m3.Manifold.cube((12, 8, 2.5)).translate((-1, 19, -.01)); g = shoe.to_mesh()
    V3, F3, L3, r3 = SC.flat_soles(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), np.full(shoe.num_tri(), 3))
    check("arch and hollow heel are filled to one flat sole, in the shoe's colour", len(r3) == 1 and r3[0]["before"] < 135 and r3[0]["after"] > 235 and set(L3) == {3} and meshops.open_edge_count(F3, len(V3)) == 0, str(r3))
    rc2, out2 = run(HERE / "kit.py", "soles", tmp / "JOB.yaml", tmp / "flat.npz", tmp / "flat2.npz")
    check("an already flat model is left unchanged", rc2 == 0 and "already flat" in out2
          and len(np.load(tmp / "flat2.npz")["f"]) == len(f))
    Vs, Fs = sphere(20.0, 48)                                       # a ball: 1.5 mm cannot make it stand
    np.savez(tmp / "ball.npz", v=Vs, f=Fs, l=np.zeros(len(Fs), np.int16))
    rc3, out3 = run(HERE / "kit.py", "soles", tmp / "JOB.yaml", tmp / "ball.npz", tmp / "ball_flat.npz")
    check("a sole still under 80 % after the deepest cut FAILS", rc3 == 1 and "NOT FLAT" in out3)


def test_split(tmp):
    print("split")
    from pipeline import parts as PT
    V, F = sphere(20.0, 64, (1.6, 1, 1))
    cen = V[F].mean(1)
    lab = (cen[:, 2] > 0).astype(int)
    person = (cen[:, 0] > 3).astype(int)
    isl = (np.linalg.norm(cen - [-25, 0, 10], axis=1) < 3) & (cen[:, 1] < 0)
    person[isl] = 1
    parts, rep = PT.split(V, F, lab, person, ["a", "b"], log=lambda *_: None)
    ok = all(r["ok"] and r["bodies"] == 1 and r["open_edges"] == 0 for r in rep["parts"])
    check("two people: both parts closed, one body, manifold", ok and rep["ok"])
    check("an island of one person inside another is moved, not made a sliver",
          rep["island_faces_moved"] == int(isl.sum()), f"{int(isl.sum())} faces")
    check("parts add up to the whole volume", abs(rep["volume_parts_mm3"] - rep["volume_in_mm3"]) < 1e-3 * rep["volume_in_mm3"],
          f"{rep['volume_parts_mm3']:.0f} vs {rep['volume_in_mm3']:.0f} mm3")
    g0, g1 = parts[0], parts[1]
    c0 = np.sort(np.round(g0["v"][g0["f"][g0["cap"]]].mean(1), 6), 0)
    c1 = np.sort(np.round(g1["v"][g1["f"][g1["cap"]]].mean(1), 6), 0)
    check("glue faces are shared exactly by both parts", c0.shape == c1.shape and np.allclose(c0, c1))
    ang = np.arctan2(cen[:, 1], cen[:, 0])
    person3 = ((ang + np.pi) / (2 * np.pi / 3)).astype(int).clip(0, 2)
    np.save(tmp / "person3.npy", person3)
    np.savez(tmp / "three.npz", v=V, f=F, l=lab.astype(np.int16))
    (tmp / "JOB.yaml").write_text(JOB)
    rc, out = run(HERE / "kit.py", "split", tmp / "JOB.yaml", tmp / "three.npz", tmp / "parts", "--person", tmp / "person3.npy", "--no-sole-check")
    rep3 = json.loads((tmp / "parts" / "parts_report.json").read_text()) if (tmp / "parts" / "parts_report.json").is_file() else {}
    check("three people meeting along one line: 3 closed parts (kit.py split)",
          rc == 0 and rep3.get("ok") and all((tmp / "parts" / f"{n}.npz").is_file() for n in "abc"), out.strip().splitlines()[-1])
    check("three parts add up to the whole volume",
          rep3 and abs(rep3["volume_parts_mm3"] - rep3["volume_in_mm3"]) < 1e-3 * rep3["volume_in_mm3"])
    # the family 70th defect: a copied sliver riding along as a second body
    p = dict(parts[0])
    nv, f0 = len(p["v"]), p["f"]
    p["v"] = np.vstack([p["v"], p["v"]])
    p["f"] = np.vstack([f0, f0[:300] + nv])
    for k in ("l", "cap", "src"):
        p[k] = np.r_[p[k], p[k][:300]]
    r = PT.check_part(p)
    check("a duplicate sliver as a second body FAILS the part check",
          not r["ok"] and r["bodies"] == 2 and any("duplicates the main body" in s for s in r["problems"]),
          r["problems"][1] if len(r["problems"]) > 1 else "")
    q, dropped = PT.drop_extra_bodies(p)
    check("drop_extra_bodies removes it and the part passes again", dropped == 300 and PT.check_part(q)["ok"])
    V2, F2 = sphere(4.0, 16)
    p2 = dict(parts[0])
    p2["v"] = np.vstack([parts[0]["v"], V2 + [0, 0, 60]])
    p2["f"] = np.vstack([parts[0]["f"], F2 + len(parts[0]["v"])])
    for k in ("l", "cap", "src"):
        p2[k] = np.r_[parts[0][k], np.zeros(len(F2), parts[0][k].dtype)]
    r2 = PT.check_part(p2)
    q2, d2 = PT.drop_extra_bodies(p2)
    check("a loose piece that is NOT a duplicate fails and is never dropped silently",
          not r2["ok"] and any("a loose piece" in s for s in r2["problems"]) and d2 == 0)
    hole = dict(parts[1])
    hole["f"] = hole["f"][:-5]
    for k in ("l", "cap", "src"):
        hole[k] = hole[k][:-5]
    check("an open part FAILS", not PT.check_part(hole)["ok"])
    person4 = ((ang + np.pi) / (2 * np.pi / 4)).astype(int).clip(0, 3)   # four people at one point: not supported
    try:
        PT.split(V, F, lab, person4, list("abcd"), log=lambda *_: None)
        msg = "no error"
    except PT.SplitError as e:
        msg = str(e)
    check("an unsupported seam layout stops with a message, never a broken part", msg != "no error", msg[:70])


def test_base(tmp):
    print("base")
    from pipeline import basekit as BK
    import manifold3d as m3
    g = m3.Manifold.cube([60, 30, 100], True).translate([3, 5, 50]).to_mesh()
    V = np.asarray(g.vert_properties)[:, :3].astype(float)
    F = np.asarray(g.tri_verts).reshape(-1, 3)
    np.savez(tmp / "fig.npz", v=V, f=F, l=np.zeros(len(F), np.int16))
    (tmp / "JOB.yaml").write_text(JOB)
    rc, out = run(HERE / "kit.py", "base", tmp / "JOB.yaml", tmp / "base", "--figure", tmp / "fig.npz")
    info = json.loads((tmp / "base" / "selftest-base.base.json").read_text(encoding="utf-8")) if rc == 0 else {}
    check("base + plaque from JOB.yaml: closed, one body each, read-back identical",
          rc == 0 and info.get("ok") and info["readback"]["ok"] and all(c["open_edges"] == 0 and c["bodies"] == 1
                                                                        for c in info["checks"].values()),
          f"{info.get('base_mm')} mm, plaque {info.get('plaque_mm')}" if info else out[-200:])
    check("text only by default: two filaments, no heart", info and len(info["colours"]) == 2 and not info["heart"])
    check("pocket by default, sized from the figure's flat bottom", info and info["pocket_depth_mm"] == 1.0)
    fit = BK.measure_fit(V, F)
    b = BK.build(fit, {"text": ["Keep Climbing"], "flat_top": True, "heart": True}, log=lambda *_: None)
    rb = BK.write_3mf(tmp / "flat.3mf", b)
    check("flat top + heart: three filaments, top has no pocket",
          b["info"]["ok"] and rb["ok"] and len(rb["filaments"]) == 3 and min(rb["faces_per_slot"]) > 0
          and b["info"]["pocket_depth_mm"] == 0.0)
    b2 = BK.build(fit, {"text": ["Café Zoë — 70"]}, log=lambda *_: None)
    check("UTF-8 Latin text (accents, dash)", b2["info"]["ok"] and b2["info"]["text_engine"] == ["textpath"])
    try:
        BK.build(fit, {"text": ["你好"]}, log=lambda *_: None)
        msg = "no error"
    except BK.BaseError as e:
        msg = str(e)
    check("a glyph the font lacks stops the build (no empty boxes on a plaque)", "no glyph" in msg, msg[:60])
    try:
        BK.build(fit, {"text": ["x"], "hart": True}, log=lambda *_: None)
        msg = "no error"
    except BK.BaseError as e:
        msg = str(e)
    check("an unknown base setting is an error", "unknown base setting" in msg)
    if BK._openscad():
        b3 = BK.build(fit, {"text": ["ಶುಭಾಶಯಗಳು", "जन्मदिन"]},
                      log=lambda *_: None)
        check("Indic text (Kannada, Devanagari) is shaped through OpenSCAD", b3["info"]["ok"]
              and b3["info"]["text_engine"] == ["openscad"], f"thinnest stroke {b3['info']['min_stroke_mm']} mm")
    else:
        print("  [SKIP] Indic text: OpenSCAD not installed")
    wide = BK.build(fit, {"text": ["A very long line of text that needs room"]}, log=lambda *_: None)
    check("base width grows with the text", wide["info"]["base_mm"][0] > b["info"]["base_mm"][0],
          f"{wide['info']['base_mm'][0]} mm")


def test_export(tmp):
    print("export")
    (tmp / "JOB.yaml").write_text(JOB)
    V, F = column(30.0, 24.0, 96, 120)
    zc = V[F].mean(1)[:, 2]
    L = np.clip((zc / 4.0).astype(int), 0, 5).astype(np.int16)        # six colours stacked 4 mm each
    np.savez(tmp / "stack.npz", v=V, f=F, l=L)
    rc, out = run(HERE / "kit.py", "export", tmp / "JOB.yaml", tmp / "out", tmp / "stack.npz", "--no-gate")
    plan = json.loads((tmp / "out" / "selftest-stack.plan.json").read_text())
    check("no plan at the tilt -> planned upright, and the notes say so",
          rc == 0 and plan["tilt_deg"] == 0 and not plan["tried"][0]["ok"] and "upright" in plan["why"], plan.get("why", "")[:70])
    check("six colours on four heads: two pauses with heights and layer numbers",
          len(plan["pauses"]) == 2 and all(p["layer"] > 0 and p["gap_mm"] >= 0.5 for p in plan["pauses"]),
          ", ".join(f"{p['tool']} at {p['pause_at_mm']} mm" for p in plan["pauses"]))
    Vr, Fr, S, hexes = pp.load_painted(tmp / "out" / "selftest-stack-U1.3mf")
    cz = Vr[Fr].mean(1)[:, 2]
    ok = len(hexes) == 4
    for p_ in plan["pauses"]:
        tool = int(p_["tool"][1:])
        below, above = (S == tool) & (cz < p_["window_mm"][0]), (S == tool) & (cz > p_["window_mm"][1])
        ok &= bool(below.any() and above.any()) and not bool(((S == tool) & ~below & ~above).any())
    check("exported 3MF: 4 filaments, each swapped head prints below and above its pause, nothing inside it", ok)
    notes = (tmp / "out" / "selftest-stack.print-notes.txt").read_text(encoding="utf-8")
    check("print notes state the tilt, the pauses and 0 mm2 hand-paint",
          "upright" in notes and "PAUSE at" in notes and "Hand-painting: 0 mm2" in notes)
    V2, F2 = column(15.0, 40.0, 96, 40)
    c2 = V2[F2].mean(1)
    L2 = np.clip(((np.arctan2(c2[:, 1], c2[:, 0]) + np.pi) / (2 * np.pi / 5)).astype(int), 0, 4).astype(np.int16)
    np.savez(tmp / "stripes.npz", v=V2, f=F2, l=L2)                   # five colours side by side at every height
    rc, out = run(HERE / "kit.py", "export", tmp / "JOB.yaml", tmp / "out", tmp / "stripes.npz", "--no-gate")
    check("five colours at one height, both orientations: exit 2, colliding colours named, no file",
          rc == 2 and "NO 4-HEAD PLAN" in out and "skin" in out and not (tmp / "out" / "selftest-stripes-U1.3mf").exists())
    rc, out = run(HERE / "kit.py", "export", tmp / "JOB.yaml", tmp / "out", tmp / "stripes.npz", "--no-gate",
                  "--merge", "red=white")
    plan = json.loads((tmp / "out" / "selftest-stripes.plan.json").read_text())
    check("--merge (owner-approved) gives a plan and is written in the notes",
          rc == 0 and plan["merged"] == {"red": "white"} and plan["tilt_deg"] == -34.5, plan.get("print", ""))
    V3, F3 = column(15.0, 40.0, 96, 80)
    L3 = (V3[F3].mean(1)[:, 2] > 20).astype(np.int16)
    np.savez(tmp / "two.npz", v=V3, f=F3, l=L3)
    rc, out = run(HERE / "kit.py", "export", tmp / "JOB.yaml", tmp / "out", tmp / "two.npz", "--no-gate")
    plan = json.loads((tmp / "out" / "selftest-two.plan.json").read_text())
    check("a part that fits the heads is planned at the print tilt with no pauses",
          rc == 0 and plan["tilt_deg"] == -34.5 and plan["pauses"] == [] and len(plan["heads"]) == 2)


def test_swaps(tmp):
    """export_paint.py --swap: several swaps on one head, with another swap moving a colour off that head."""
    print("swaps")
    V, F = column(15.0, 50.0, 96, 200)
    zc = V[F].mean(1)[:, 2]
    L = np.full(len(F), 3, np.int16)                                  # 3 = body
    L[zc < 10] = 0                                                    # 0 = silver shoes ...
    L[zc > 40] = 0                                                    # ... and silver hair
    L[(zc > 15) & (zc < 20)] = 1                                      # 1 = gold trim
    L[(zc > 25) & (zc < 30)] = 2                                      # 2 = white eyes
    np.savez(tmp / "multi.npz", v=V, f=F, l=L)
    pal = "#8C979D,#0E0E10,#FFCC33,#E6BAA8"
    base = [HERE / "export_paint.py", tmp / "multi.npz"]
    # head 1: silver shoes -> gold -> white; the silver hair moves to head 3; body on head 4
    rc, out = run(*base, tmp / "valid.3mf", "--palette", pal, "--to-slot", "0,0,0,3", "--tilt-x", "0", "--no-gate",
                  "--swap", "1:0@14.5", "--swap", "2:0@24.5", "--swap", "0:2@39.5")
    ok = rc == 0 and (tmp / "valid.3mf").is_file()
    if ok:
        Vr, Fr, S, _ = pp.load_painted(tmp / "valid.3mf")
        cz = Vr[Fr].mean(1)[:, 2]
        ok = bool((S[cz > 40] == 3).all()) and bool((S[cz < 10] == 1).all()) \
            and bool((S[(cz > 15) & (cz < 20)] == 1).all()) and bool((S[(cz > 25) & (cz < 30)] == 1).all()) \
            and bool((S[(cz > 10) & (cz < 15)] == 4).all())
    check("valid multi-swap plan (silver -> gold -> white on one head, silver hair moved away) exports", ok,
          out.strip().splitlines()[-1][:80] if out.strip() else "")
    # the same three colours on one head WITHOUT moving the hair is also valid: its faces start above the last swap
    rc, out = run(*base, tmp / "valid2.3mf", "--palette", pal, "--to-slot", "0,0,0,3", "--tilt-x", "0", "--no-gate",
                  "--swap", "1:0@14.5", "--swap", "2:0@24.5")
    check("valid: order of --swap arguments does not matter",
          rc == 0 and run(*base, tmp / "valid3.3mf", "--palette", pal, "--to-slot", "0,0,0,3", "--tilt-x", "0",
                          "--no-gate", "--swap", "0:2@39.5", "--swap", "2:0@24.5", "--swap", "1:0@14.5")[0] == 0)
    # one label swapped twice: the body's middle band to head 2, its top band to head 1, the hair to head 2
    rc, out = run(*base, tmp / "twice.3mf", "--palette", pal, "--to-slot", "0,2,2,3", "--tilt-x", "0", "--no-gate",
                  "--swap", "3:1@19.5", "--swap", "3:0@29.5", "--swap", "0:1@39.5")
    ok = rc == 0
    if ok:
        Vr, Fr, S, _ = pp.load_painted(tmp / "twice.3mf")
        cz = Vr[Fr].mean(1)[:, 2]
        ok = bool((S[(cz > 20) & (cz < 25)] == 2).all()) and bool((S[(cz > 30) & (cz < 40)] == 1).all())             and bool((S[cz > 40] == 2).all()) and bool((S[(cz > 10) & (cz < 15)] == 4).all())
    check("valid: one colour swapped twice (each swap owns only the faces up to the next swap)", ok,
          out.strip().splitlines()[-1][:80] if out.strip() else "")
    # clash: the body (10-15, 20-25, 30-40 mm) is swapped onto head 1 too; it overlaps the gold and white there
    rc, out = run(*base, tmp / "clash.3mf", "--palette", pal, "--to-slot", "0,1,1,3", "--tilt-x", "0", "--no-gate",
                  "--swap", "1:0@14.5", "--swap", "3:0@9.5")
    check("clashing multi-swap plan (two swapped colours overlap in height on one head) is rejected",
          rc != 0 and "swap" in out and not (tmp / "clash.3mf").exists(), out.strip().splitlines()[-1][:90])
    # clash: gold swapped onto the head that still prints the body at the same heights
    rc, out = run(*base, tmp / "clash2.3mf", "--palette", pal, "--to-slot", "0,1,2,3", "--tilt-x", "0", "--no-gate",
                  "--swap", "1:3@14.5")
    check("a swap onto a head that prints another colour at that height is rejected",
          rc != 0 and "swap 1:3@14.5" in out, out.strip().splitlines()[-1][:90])
    # margin: the body starts 0.0 mm above the shoes; a swap needs 0.25 mm of clear height under it
    rc, out = run(*base, tmp / "clash3.3mf", "--palette", pal, "--to-slot", "0,1,2,3", "--tilt-x", "0", "--no-gate",
                  "--swap", "3:0@9.9")
    check("a swap with under 0.25 mm of clear height below it is rejected", rc != 0 and "swap 3:0@9.9" in out,
          out.strip().splitlines()[-1][:90])


def main():
    GROUPS.update({"soles": test_soles, "split": test_split, "base": test_base, "export": test_export,
                   "swaps": test_swaps})
    sys.modules.setdefault("selftest_build", sys.modules[__name__])
    import selftest_build_gaps  # noqa: F401  (adds the group "gaps")
    groups = GROUPS
    want = sys.argv[1:] or list(groups)
    with tempfile.TemporaryDirectory(prefix="build-selftest-") as td:
        for g in want:
            sub = Path(td) / g
            sub.mkdir()
            groups[g](sub)
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
