#!/usr/bin/env python3
"""Offline fixtures for the fragile-feature gate and its fix (scripts/fragile_gate.py, scripts/fragile_fix.py).

    python scripts/selftest_fragile.py        # ~2 min; no keys, no network; the slice case skips without OrcaSlicer

Why: family #00025 v11 lost a 26 h print when free-standing glasses rims snapped at support removal, after a
thickness-only check had passed them.  Each fixture below is a small synthetic model of one case the gate must get
right, plus the controls that must pass:
  thick body                 PASS  (nothing thin)
  thin cantilever rod        FAIL  (1.2 x 1.2 mm, 24 mm long: free span, joined %, section)
  deep stepped blade         FAIL  (1.2 x 2.4-3.2 mm, 24 mm: its skeleton is part sheet; length and span stay true)
  free glasses ring          FAIL  (rims 1.2 x 1.6 mm standing 2.5 mm off a face, held at the nose and the arm ends:
                                    the r3 / v11 construction)
  the same ring on the face  PASS  (rims fused flat to the face)
  fix the free ring          PASS  (fragile_fix.py: joins + lintel; frame colour only; new file; one closed body)
  --front-hidden             fill that would show above a frame bar from the level front is cut; hidden fill stays
`selftest.py` and the other selftests are untouched.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PY = sys.executable
RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append(bool(cond))
    print(f"  {'ok  ' if cond else 'FAIL'}  {name:<58} {detail}")


def run(*args):
    r = subprocess.run([PY, *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def box(x0, x1, y0, y1, z0, z1):
    import manifold3d as mf
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def save(m, path, frame=lambda c: np.zeros(len(c), bool), edge=0.45):
    """Refine, label (0 skin, 1 frame where frame(centroids)), save as a working npz."""
    mg = m.refine_to_length(edge).to_mesh()
    V = np.asarray(mg.vert_properties)[:, :3].astype(np.float64)
    F = np.asarray(mg.tri_verts).astype(np.int64)
    L = frame(V[F].mean(1)).astype(np.int32)
    np.savez(path, v=V, f=F.astype(np.int32), l=L)
    return V, F, L


def glasses(standoff):
    """A head block with a pair of glasses: rims 1.2 wide x 1.6 deep, `standoff` mm in front of the face (y = 0)."""
    head = box(-14.5, 14.5, 0, 30, 0, 40)
    y1 = -standoff
    y0 = y1 - 1.6
    fr = None
    for cx in (-8.7, 8.7):
        ring = box(cx - 7.5, cx + 7.5, y0, y1, 20, 31) - box(cx - 6.3, cx + 6.3, y0 - 1, y1 + 1, 21.2, 29.8)
        fr = ring if fr is None else fr + ring
    if standoff > 0.2:
        for sx in (-1, 1):                                       # nose pads, as on r3: the only join to the face
            fr = fr + box(sx * 1.2 - 0.6, sx * 1.2 + 0.6, y1 - 0.2, 0.3, 22.5, 25.5)
            # arms along the head sides, 1 mm off, ending in the head (the ear)
            xa0, xa1 = (15.5, 17.0) if sx > 0 else (-17.0, -15.5)
            fr = fr + box(xa0, xa1, y1 - 0.2, 14, 28.8, 30.8)
            fr = fr + box(min(xa0, sx * 14.0), max(xa1, sx * 14.0), 12, 14, 28.8, 30.8)
    return head + fr


def frame_side(c):
    return (c[:, 1] < -0.01) | (np.abs(c[:, 0]) > 14.51)


def main():
    try:
        import manifold3d  # noqa: F401
        import embreex  # noqa: F401
    except ImportError as e:
        print(f"selftest_fragile needs manifold3d and embreex (the e3d venv): {e}")
        return 1
    import fragile_gate as FG
    import meshops
    tmp = Path(tempfile.mkdtemp(prefix="fragile_"))
    quiet = lambda *a, **k: None

    print("1. voxels and the thick body")
    V, F, L = save(box(0, 30, 0, 20, 0, 40), tmp / "thick.npz")
    solid, org = FG.voxelize(V, F, 0.2)
    vol = solid.sum() * 0.2 ** 3
    check("voxel volume of a 30 x 20 x 40 box", abs(vol - 24000) / 24000 < 0.02, f"{vol:.0f} mm3")
    rep = FG.run(tmp / "thick.npz", tmp / "thick", log=quiet)
    check("thick body: PASS, nothing failing", rep["pass"] and not rep["failing"], f"{rep['features_found']} thin features")
    check("report and picture written", (tmp / "thick" / "fragile.json").is_file() and (tmp / "thick" / "fragile.png").is_file())

    print("2. thin cantilever rod")
    save(box(0, 30, 0, 20, 0, 40) + box(30, 54, 9.4, 10.6, 20, 21.2), tmp / "rod.npz")
    rep = FG.run(tmp / "rod.npz", tmp / "rod", log=quiet)
    bad = [f for f in rep["features"] if f["fail"]]
    check("rod: FAIL", not rep["pass"] and len(bad) == 1, "; ".join(bad[0]["fail"]) if bad else "")
    if bad:
        f = bad[0]
        check("rod: free span about 18 mm (24 mm rod, 6 mm joined)", 14.5 <= f["free_span_mm"] <= 20.0, f"{f['free_span_mm']} mm")
        check("rod: section about 1.44 mm2", 1.1 <= f.get("free_section_median_mm2", 0) <= 1.8, f"{f.get('free_section_median_mm2')} mm2")
        check("rod: all three geometry rules named", len(f["fail"]) == 3, str(len(f["fail"])))
    rc, _ = run(HERE / "fragile_gate.py", tmp / "rod.npz", "-o", tmp / "rod_cli")
    check("CLI exit code 1 on FAIL", rc == 1, f"rc {rc}")
    rc, _ = run(HERE / "fragile_gate.py", tmp / "thick.npz", "-o", tmp / "thick_cli")
    check("CLI exit code 0 on PASS", rc == 0, f"rc {rc}")

    print("2b. deep stepped blade (a rim deepened by a voxel fill): its skeleton grows spurs and sheets")
    m = box(0, 30, 0, 20, 0, 40)
    for i in range(40):                      # 1.2 mm wide, 2.4 / 3.2 mm deep in 0.6 mm steps, 24 mm long
        m = m + box(30 + 0.6 * i, 30.6 + 0.6 * i, 9.4, 10.6, 20, 22.4 if i % 2 == 0 else 23.2)
    save(m, tmp / "blade.npz")
    rep = FG.run(tmp / "blade.npz", tmp / "blade", log=quiet)
    fb = max(rep["features"], key=lambda f: f.get("centre_line_mm", 0), default={})
    check("blade 24 mm: centre line < 40 mm (summed sheet: 48.5)", 0 < fb.get("centre_line_mm", 0) < 40,
          f"{fb.get('centre_line_mm')} mm")
    check("blade: free span 14.5-22 mm, like the rod (summed: 37.5)", 14.5 <= fb.get("free_span_mm", 0) <= 22.0,
          f"{fb.get('free_span_mm')} mm")
    check("blade: section about 3.4 mm2, still FAIL on span", 2.6 <= fb.get("section_median_mm2", 0) <= 4.4 and fb.get("fail"),
          f"{fb.get('section_median_mm2')} mm2")

    print("3. glasses: free ring fails, ring on the face passes")
    save(glasses(2.5), tmp / "ring.npz", frame_side)
    rep_ring = FG.run(tmp / "ring.npz", tmp / "ring", frame_labels=[1], log=quiet)
    fr = [f for f in rep_ring["features"] if f["fail"] and f["label"] == 1]
    check("free ring: FAIL on the frame colour", not rep_ring["pass"] and len(fr) >= 1,
          "; ".join(fr[0]["fail"]) if fr else "")
    if fr:
        check("free ring: joined < 70 % and free span > 13 mm", min(f["joined_pct"] for f in fr) < 70 and
              max(f["free_span_mm"] for f in fr) > 13, f"{fr[0]['joined_pct']} %, {fr[0]['free_span_mm']} mm")
    save(glasses(0.0), tmp / "ring_on.npz", frame_side)
    rep = FG.run(tmp / "ring_on.npz", tmp / "ring_on", frame_labels=[1], log=quiet)
    check("ring fused flat to the face: PASS", rep["pass"], f"{rep['features_found']} thin features")

    print("4. fix the free ring")
    h0 = hashlib.md5((tmp / "ring.npz").read_bytes()).hexdigest()
    rc, txt = run(HERE / "fragile_fix.py", tmp / "ring.npz", "-o", tmp / "fix", "--frame-labels", 1)
    fixed = tmp / "fix" / "ring_fixed.npz"
    check("fragile_fix exits 0 and writes a NEW file", rc == 0 and fixed.is_file(), txt.strip().splitlines()[-1][:70] if txt.strip() else "")
    check("input part untouched", hashlib.md5((tmp / "ring.npz").read_bytes()).hexdigest() == h0)
    if fixed.is_file():
        j = json.loads((tmp / "fix" / "fix.json").read_text())
        check("gate after the fix: PASS", j["after"]["pass"], f"joined {j['before']['frame_joined_pct']} -> "
              f"{j['after']['frame_joined_pct']} %, span {j['before']['frame_free_span_mm']} -> {j['after']['frame_free_span_mm']} mm")
        z0, z1 = np.load(tmp / "ring.npz"), np.load(fixed)
        V1, F1, L1 = z1["v"], z1["f"].astype(np.int64), z1["l"]
        check("fixed part: closed, one body", meshops.open_edge_count(F1, len(V1)) == 0 and meshops.body_count(F1, len(V1)) == 1)
        a0 = meshops.face_areas(z0["v"], z0["f"].astype(np.int64)); a1 = meshops.face_areas(V1, F1)
        skin0, skin1 = a0[z0["l"] == 0].sum(), a1[L1 == 0].sum()
        check("only frame colour was added (skin area never grows)", skin1 <= skin0 + 0.5 and a1[L1 == 1].sum() > a0[z0["l"] == 1].sum(),
              f"skin {skin0:.0f} -> {skin1:.0f} mm2")
        lo = V1[np.unique(F1[L1 == 1])][:, 2].min()
        check("nothing added below the frame (level front view kept)", lo >= z0["v"][np.unique(z0["f"][z0["l"] == 1])][:, 2].min() - 0.15, f"{lo:.2f}")
        bl = tmp / "fix" / "ring_blockers.npy"
        check("support-blocker faces chosen under the lens tops", bl.is_file() and np.load(bl).sum() > 100,
              str(int(np.load(bl).sum())) if bl.is_file() else "")

    print("4b. --front-hidden: nothing new in the level front view")
    import fragile_fix as FX
    # a skin wall (front face at y = 0) with a frame bar 2.4 mm in front of it; a fill block from the bar back into
    # the wall that also rises 2.8 mm above the bar (the black a brow join would show between brow and rim)
    Vw, Fw, Lw = save(box(-10, 10, 0, 5, 0, 40) + box(-8, 8, -4, -2.4, 20, 21.2), tmp / "wall.npz", lambda c: c[:, 1] < -0.01)
    vis = FX._vis_of(Vw, Fw, Lw, 1, np.flatnonzero(Lw == 1)[:1], [0, -1, 0])
    org = np.array([-6.0, -2.37, 20.1])
    blk = np.ones((200, 56, 65), bool)                           # 12 x 3.4 x 3.9 mm at 0.06 mm
    out = FX._front_clip(blk, org, np.eye(3), vis, quiet, "test")
    yy = org[1] + np.arange(56) * FX.VX
    zz = org[2] + np.arange(65) * FX.VX
    open_air, behind_bar, in_skin = yy < -0.1, zz < 21.0, yy > 0.4
    check("fill seen above the bar from the front is removed", not out[:, open_air][:, :, zz > 21.3].any(),
          f"{int(out[:, open_air][:, :, zz > 21.3].sum())} voxels left")
    check("fill behind the bar and inside the skin is kept", out[:, open_air][:, :, behind_bar].mean() > 0.95 and
          out[:, in_skin].mean() > 0.95, f"{out[:, open_air][:, :, behind_bar].mean() * 100:.0f} %, {out[:, in_skin].mean() * 100:.0f} %")
    rc, txt = run(HERE / "fragile_fix.py", tmp / "ring.npz", "-o", tmp / "fixfh", "--frame-labels", 1, "--front-hidden")
    jf = json.loads((tmp / "fixfh" / "fix.json").read_text()) if (tmp / "fixfh" / "fix.json").is_file() else {}
    check("--front-hidden on the free ring: runs, logs the clip, gate PASS", rc == 0 and "front-hidden: joins" in txt and
          "front-hidden: lintel" in txt and jf.get("after", {}).get("pass"), f"rc {rc}")

    print("5.no invented geometry for a non-frame feature")
    rc, txt = run(HERE / "fragile_fix.py", tmp / "rod.npz", "-o", tmp / "fixrod", "--frame-labels", 1)
    check("rod: nothing changed, options listed, exit 1", rc == 1 and "option 1" in txt and not (tmp / "fixrod" / "rod_fixed.npz").exists())
    rc, txt = run(HERE / "fragile_gate.py", "--help")
    check("gate --help says why it exists", rc == 0 and "26-hour" in txt and "strength_check" in txt)
    rc, txt = run(HERE / "fragile_fix.py", "--help")
    check("fix --help says why it exists", rc == 0 and "LINTEL" in txt and "never writes in place" in txt)

    print("6. export with blockers, and the slicer (skips without OrcaSlicer)")
    import slice_cli
    three = tmp / "Ring-U1.3mf"
    rc, txt = run(HERE / "export_paint.py", tmp / "ring.npz", three, "--palette", "#DEA485,#141414", "--to-slot", "0,1",
                  "--tilt-x", "0", "--name", "Ring", "--no-gate")
    if rc or not three.is_file():
        check("export_paint wrote the fixture 3MF", False, txt[-120:])
    else:
        rc, txt = run(HERE / "fragile_fix.py", tmp / "ring.npz", "-o", tmp / "fix3", "--frame-labels", 1, "--src-3mf", three)
        f3 = tmp / "fix3" / "Ring-U1_fixed.3mf"
        n = 0
        if f3.is_file():
            zf = zipfile.ZipFile(f3)
            n = sum(zf.read(nm).count(b'paint_supports="8"') for nm in zf.namelist() if nm.startswith("3D/"))
        check("fixed 3MF carries paint_supports blockers", n > 100, f"{n} triangles")
        if not slice_cli.SLICERS["snapmaker"].exists():
            print("  skip  slicer case: OrcaSlicer not installed")
        elif f3.is_file():
            rc0, t0 = run(HERE / "fragile_gate.py", three, "-o", tmp / "s_before", "--slice", "--frame-labels", 2)
            rc1, t1 = run(HERE / "fragile_gate.py", f3, "-o", tmp / "s_after", "--slice", "--frame-labels", 2)
            jb = json.loads((tmp / "s_before" / "fragile.json").read_text()) if (tmp / "s_before" / "fragile.json").is_file() else {}
            ja = json.loads((tmp / "s_after" / "fragile.json").read_text()) if (tmp / "s_after" / "fragile.json").is_file() else {}
            sb, sa = jb.get("slice") or {}, ja.get("slice") or {}
            check("sliced: supports mapped back to the model", sb.get("support_interface_moves", 0) > 0 and "trapped" in sb,
                  f"{sb.get('support_interface_moves')} interface moves, {sb.get('touch_thin')} on thin features")
            check("sliced: free ring FAILS (exit 1)", rc0 == 1)
            check("sliced: no support trapped in a lens after the fix", sa.get("trapped", 99) <= 2,
                  f"trapped {sb.get('trapped')} -> {sa.get('trapped')}")
    n_ok = sum(RESULTS)
    print(f"\n{n_ok}/{len(RESULTS)} checks passed" + ("" if n_ok == len(RESULTS) else "  <-- FAILURES"))
    return 0 if n_ok == len(RESULTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
