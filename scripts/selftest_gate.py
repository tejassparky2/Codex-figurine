#!/usr/bin/env python3
"""Offline fixtures for the delivery gate, pause planner and G-code checker.

    python scripts/selftest_gate.py            # ~1 min; slicer tests skip if no slicer

Each fixture reproduces a defect class that escaped to the owner before
(research report 2026-11-30) and asserts that the tool catches it, plus a clean
control that must pass.  `selftest.py` (the original 25 checks) is untouched.
"""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mesh3mf  # noqa: E402

PY = sys.executable
RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append(bool(cond))
    print(f"  {'ok  ' if cond else 'FAIL'}  {name:<48} {detail}")


def run(*args):
    r = subprocess.run([PY, *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


# ------------------------------------------------------------- geometry ---
def sphere(r=20.0, n=96, zc=None):
    zc = r if zc is None else zc
    th = np.linspace(0, np.pi, n + 1)
    ph = np.linspace(0, 2 * np.pi, 2 * n, endpoint=False)
    V = [[0, 0, r]]
    for t in th[1:-1]:
        for p in ph:
            V.append([r * np.sin(t) * np.cos(p), r * np.sin(t) * np.sin(p), r * np.cos(t)])
    V.append([0, 0, -r])
    V = np.array(V) + [0, 0, zc]
    m = 2 * n
    F = [[0, 1 + j, 1 + (j + 1) % m] for j in range(m)]
    for i in range(n - 2):
        a, b = 1 + i * m, 1 + (i + 1) * m
        for j in range(m):
            F += [[a + j, b + j, b + (j + 1) % m], [a + j, b + (j + 1) % m, a + (j + 1) % m]]
    last, a = len(V) - 1, 1 + (n - 2) * m
    F += [[a + j, last, a + (j + 1) % m] for j in range(m)]
    return V, np.array(F)


def cylinder(r=15.0, h=40.0, n=128, rings=80):
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = [[0, 0, 0], [0, 0, h]]
    for k in range(rings + 1):
        z = h * k / rings
        V += [[r * np.cos(t), r * np.sin(t), z] for t in ang]
    V = np.array(V)
    ring = lambda k: 2 + k * n
    F = []
    for j in range(n):
        F.append([0, ring(0) + (j + 1) % n, ring(0) + j])            # bottom
        F.append([1, ring(rings) + j, ring(rings) + (j + 1) % n])    # top
    for k in range(rings):
        a, b = ring(k), ring(k + 1)
        for j in range(n):
            F += [[a + j, a + (j + 1) % n, b + (j + 1) % n], [a + j, b + (j + 1) % n, b + j]]
    return V, np.array(F)


def write(path, V, F, slots, hexes):
    codes = [mesh3mf.PAINT_CODES[s - 1] if s > 1 else "" for s in slots]
    mesh3mf.write_bambu_project(path, [(V, F, codes)], hexes)
    return path


HEX4 = ["#E6BAA8", "#0E0E10", "#F1ECE1", "#17254F"]


def main():
    tmp = Path(tempfile.mkdtemp(prefix="gate-selftest-"))
    print(f"workspace {tmp}")

    # 1. clean two-colour sphere -------------------------------------------------
    V, F = sphere()
    cen = V[F].mean(1)
    base = np.where(cen[:, 2] > 25, 2, 1)
    clean = write(tmp / "clean.3mf", V, F, base, HEX4[:2])
    rc, out = run(HERE / "print_gate.py", clean, "--tilt-x", "0")
    check("gate: clean 2-colour sphere passes", rc == 0, out.strip().splitlines()[-1])

    # 2. planted smooth-border rectangle (the T-shirt-back leak) -------------------
    leak = base.copy()
    box = (np.abs(cen[:, 0]) < 3) & (np.abs(cen[:, 2] - 14) < 3) & (cen[:, 1] > 0)
    leak[box] = 2
    area = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    p = write(tmp / "leak.3mf", V, F, leak, HEX4[:2])
    rc, out = run(HERE / "print_gate.py", p, "--tilt-x", "0")
    check("gate: smooth-border leak FAILS", rc == 1 and "likely paint leaks" in out,
          f"planted {area[box].sum():.1f} mm2")

    # 3. speck -----------------------------------------------------------------------
    sp = base.copy()
    one = np.flatnonzero((cen[:, 2] < 10) & (cen[:, 1] > 0))[:1]
    sp[one] = 2
    p = write(tmp / "speck.3mf", V, F, sp, HEX4[:2])
    rc, out = run(HERE / "print_gate.py", p, "--tilt-x", "0")
    check("gate: single-face speck is warned", "specks" in out,
          f"{area[one].sum():.3f} mm2")

    # 4. colorgroup-only file (imports uncoloured in Snapmaker Orca) -----------------
    p = tmp / "colorgroup.3mf"
    mesh3mf.write_colorgroup_3mf(p, V, F, base - 1, HEX4[:2])
    rc, out = run(HERE / "print_gate.py", p, "--tilt-x", "0")
    check("gate: colorgroup-only file FAILS", rc == 1 and "paint_color" in out)

    # 5. emptied <build> (blank plate) ----------------------------------------------
    p = tmp / "nobuild.3mf"
    with zipfile.ZipFile(clean) as zi, zipfile.ZipFile(p, "w") as zo:
        for n in zi.namelist():
            d = zi.read(n)
            if n == "3D/3dmodel.model":
                d = re.sub(rb"<build>.*?</build>", b"<build></build>", d, flags=re.S)
            zo.writestr(n, d)
    rc, out = run(HERE / "print_gate.py", p, "--tilt-x", "0")
    check("gate: emptied <build> FAILS", rc == 1 and "blank plate" in out)

    # 6. soles: curved fails with --base, flat passes ---------------------------------
    rc, out = run(HERE / "print_gate.py", clean, "--tilt-x", "0", "--base")
    check("gate: curved sole FAILS with --base", rc == 1 and "soles" in out)
    Vc, Fc = cylinder()
    cz = Vc[Fc].mean(1)[:, 2]
    pc = write(tmp / "cyl.3mf", Vc, Fc, np.where(cz > 20, 2, 1), HEX4[:2])
    rc, out = run(HERE / "print_gate.py", pc, "--tilt-x", "0", "--base")
    check("gate: flat-bottom cylinder passes --base", rc == 0, out.strip().splitlines()[-1])

    # 7. non-manifold: duplicate a face ----------------------------------------------
    p = write(tmp / "nonman.3mf", V, np.vstack([F, F[:1]]), np.r_[base, base[:1]], HEX4[:2])
    rc, out = run(HERE / "print_gate.py", p, "--tilt-x", "0")
    check("gate: duplicated triangle FAILS", rc == 1 and "edges not shared" in out)

    # 7b. writer precision: micro edges must survive at plate coordinates ------------
    Vp = V + [135.0, 135.0, 0.0]
    Vp[0] += [2e-6, 0, 0]                    # a 2-micron offset, as contour_split makes
    pp_ = write(tmp / "precision.3mf", Vp, F, base, HEX4[:2])
    back = mesh3mf.read_3mf(pp_).mesh.vertices
    err = float(np.abs(np.asarray(back) - Vp).max())
    check("writer: 6-decimal precision at 135 mm", err < 1e-6, f"max error {err:.2e} mm")

    # 8. pause planner: 5 colours ------------------------------------------------------
    # cylinder in 5 horizontal bands: separable upright -> one pause on one head
    bands = np.clip((cz // 8).astype(int) + 1, 1, 5)
    hex5 = HEX4 + ["#B81E1E"]
    p5 = write(tmp / "bands5.3mf", Vc, Fc, bands, hex5)
    rc, out = run(HERE / "pause_plan.py", p5, "--tilt-x", "0", "-o", tmp / "plan5.json")
    plan = json.loads((tmp / "plan5.json").read_text())
    check("pause plan: 5 stacked bands upright is feasible", rc == 0 and plan["feasible"],
          f"{len(plan.get('pauses', []))} pause(s)")
    pz = [q["pause_z_mm"] for q in plan.get("pauses", [])]
    check("pause plan: pause sits in a band gap", all(any(abs(z - g) < 4.1 for g in (8, 16, 24, 32)) for z in pz),
          f"{pz}")
    # 5 vertical stripes: all colours at every height -> infeasible
    ang = np.arctan2(Vc[Fc].mean(1)[:, 1], Vc[Fc].mean(1)[:, 0])
    stripes = ((ang + np.pi) / (2 * np.pi) * 5).astype(int) % 5 + 1
    ps = write(tmp / "stripes5.3mf", Vc, Fc, stripes, hex5)
    rc, out = run(HERE / "pause_plan.py", ps, "--tilt-x", "0", "-o", tmp / "plans.json")
    check("pause plan: 5 colours at one height is refused", rc == 2 and "NO PAUSE PLAN" in out)
    # tilt changes the answer: bands are separable upright but not at 60 deg
    rc, out = run(HERE / "pause_plan.py", p5, "--tilt-x", "-60", "-o", tmp / "plan5t.json")
    check("pause plan: same bands collide when tilted -60", rc == 2)
    # min-pause search (2026-12-03): the greedy order gave the family-70th boy 2 pauses at -45 deg where 1 fits,
    # and the owner tilts only when the tilted print needs 0-1 pause, so an inflated count sends a part upright
    import pause_plan as PP
    boy = {1: {"z": (0.0, 70.19), "gaps": [(22.29, 29.38), (55.82, 65.73)]}, 2: {"z": (6.23, 42.26), "gaps": []},
           3: {"z": (21.3, 75.74), "gaps": []}, 4: {"z": (52.65, 79.96), "gaps": []},
           5: {"z": (63.0, 73.39), "gaps": []}}
    g_ = PP.count_pauses(PP.assign_heads_segments(boy, 4, 0.3, 1.0))
    m_ = PP.count_pauses(PP.assign_heads_min_pauses(boy, 4, 0.3, 1.0))
    check("pause plan: min-pause search beats the greedy order (boy at -45: 2 -> 1)", g_ == 2 and m_ == 1,
          f"greedy {g_}, search {m_}")
    # the owner counts STOPS: two swaps with overlapping windows are one stop
    n_st, st = PP.count_stops(PP.assign_heads_segments(boy, 4, 0.3, 1.0), 0.3)
    check("pause plan: 2 swaps with overlapping windows = 1 stop", n_st == 1 and len(st[0][2]) == 2,
          f"{n_st} stop(s), window {st[0][0]:.2f}-{st[0][1]:.2f}")

    # 9. slicer round trip (skips without OrcaSlicer) -----------------------------------
    import slice_cli
    if not slice_cli.SLICERS["snapmaker"].exists():
        print("  skip  slicer tests: Snapmaker Orca not installed")
    else:
        sd = tmp / "slice"
        rc, out = run(HERE / "slice_cli.py", clean, "-o", sd)
        g = sd / "plate_1.gcode"
        check("slice_cli: painted 3MF -> G-code", rc == 0 and g.exists())
        if g.exists():
            rc, out = run(HERE / "verify_gcode.py", g, "--model", clean, "--tilt-x", "0")
            check("verify_gcode: clean slice passes", rc == 0, out.strip().splitlines()[-1])
            # swap the tools: every colour on the wrong head
            bad = sd / "swapped.gcode"
            txt = g.read_text(encoding="utf-8", errors="replace")
            txt = re.sub(r"(?m)^T0\s*$", "TX", txt)
            txt = re.sub(r"(?m)^T1\s*$", "T0", txt)
            txt = re.sub(r"(?m)^TX\s*$", "T1", txt)
            bad.write_text(txt, encoding="utf-8")
            shutil.copy(sd / "sliced.3mf", sd / "sliced_keep.3mf")
            rc, out = run(HERE / "verify_gcode.py", bad, "--model", clean, "--tilt-x", "0",
                          "--placed", sd / "sliced.3mf")
            check("verify_gcode: swapped tools FAIL the paint check", rc == 1, "")
            rc, out = run(HERE / "verify_gcode.py", g, "--expect-pause", "20")
            check("verify_gcode: missing expected pause FAILS", rc == 1 and "expected a pause" in out)

    n_ok = sum(RESULTS)
    print(f"\n{n_ok} passed, {len(RESULTS) - n_ok} failed")
    return 0 if n_ok == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
