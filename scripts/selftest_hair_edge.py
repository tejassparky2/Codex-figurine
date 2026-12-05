#!/usr/bin/env python3
"""Offline selftests for scripts/hair_edge_score.py and its WARN hook in scripts/fig.py gate.

    python scripts/selftest_hair_edge.py

No customer data, no network, no keys. Builds a synthetic watertight Pixar head sphere with painted
eyes, brows, and hairline (clean control vs jagged sawtooth hairline vs specks/slivers vs glasses),
then tests both standalone hair_edge_score.py and fig.py gate WARN integration.
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import hair_edge_score as HES  # noqa: E402
import mesh3mf  # noqa: E402

PY = sys.executable
HEX = ["#E6BAA8", "#0E0E10", "#FFFFFF", "#FFCC33"]
RESULTS: list[bool] = []


def check(name: str, cond: bool, detail: str = ""):
    RESULTS.append(bool(cond))
    print(f"  {'ok  ' if cond else 'FAIL'}  {name:<58} {detail}")


def run(*args):
    r = subprocess.run([PY, *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def make_head_sphere(r=22.0, n=120):
    """Watertight UV sphere centered at (0, 0, r) with flat latitude rings (clean hairline control)."""
    th = np.linspace(0.0, math.pi, n + 1)
    ph = np.linspace(0.0, 2.0 * math.pi, 2 * n, endpoint=False)
    V = [[0.0, 0.0, r]]
    for t in th[1:-1]:
        for p in ph:
            V.append([r * math.sin(t) * math.cos(p), r * math.sin(t) * math.sin(p), r * math.cos(t)])
    V.append([0.0, 0.0, -r])
    V = np.array(V, dtype=np.float64) + np.array([0.0, 0.0, r])
    m = 2 * n
    F = [[0, 1 + j, 1 + (j + 1) % m] for j in range(m)]
    for i in range(n - 2):
        a, b = 1 + i * m, 1 + (i + 1) * m
        for j in range(m):
            F += [[a + j, b + j, b + (j + 1) % m], [a + j, b + (j + 1) % m, a + (j + 1) % m]]
    last, a = len(V) - 1, 1 + (n - 2) * m
    F += [[a + j, last, a + (j + 1) % m] for j in range(m)]
    return V, np.array(F, dtype=np.int64)


def paint_synth_head(V, F, jagged_hair: bool = False, plant_specks: bool = False,
                     plant_sliver: bool = False, add_glasses: bool = False):
    """Paint a clean Pixar face (skin=0, black=1, white=2) on the head sphere.

    Eyes at x = +-6.5 mm, z = 22.0 mm (D = 13.0 mm), facing -Y.
    """
    cen = V[F].mean(1)
    x, y, z = cen[:, 0], cen[:, 1], cen[:, 2]
    L = np.zeros(len(F), dtype=np.uint8)
    front = y < -4.0

    # Smooth latitude-aligned hairline at z >= 32.0 mm (or jagged sawtooth when jagged_hair=True)
    if jagged_hair:
        # 18 sharp sawtooth waves across the forehead (~0.9 mm deep teeth -> >> 0.15 mm!)
        ang = np.arctan2(x, -y)
        wave = 1.15 * np.sin(ang * 26.0) * (np.abs(ang) < 1.15)
        L[z >= 32.0 + wave] = 1
    else:
        L[z >= 32.0] = 1

    # Two smooth circular eyes (white sclera r=3.2 mm, black iris r=1.8 mm)
    for ex in (-6.5, 6.5):
        d_eye = np.hypot(x - ex, z - 22.0)
        L[front & (d_eye < 3.2)] = 2
        L[front & (d_eye < 1.8)] = 1

    # Optional glasses bridge + rims across u=0 (nose bridge)
    if add_glasses:
        # Bridge right across x=0 between eyes
        L[front & (np.abs(x) <= 3.5) & (np.abs(z - 22.2) <= 1.1)] = 1
        for ex in (-6.5, 6.5):
            d_eye = np.hypot(x - ex, z - 22.0)
            L[front & (d_eye >= 3.3) & (d_eye <= 4.3)] = 1

    # Plant stray black specks on the forehead skin
    if plant_specks:
        for sx in (-4.0, -1.5, 1.5, 4.0):
            d_sp = np.hypot(x - sx, z - 29.0)
            L[front & (d_sp < 0.35)] = 1

    # Plant a narrow black sliver on the right temple
    if plant_sliver:
        L[front & (x >= 7.5) & (x <= 10.5) & (z >= 27.5) & (z <= 27.95)] = 1

    return L


def main():
    tmp = Path(tempfile.mkdtemp(prefix="hair-edge-selftest-"))
    print(f"workspace {tmp}")
    V, F = make_head_sphere(r=22.0, n=120)
    pal_p = tmp / "palette.json"
    pal_p.write_text(json.dumps({"palette": HEX, "names": ["skin", "black", "white", "gold"]}))

    # 1. Clean head control -> OK (rc 0, 0 notches, 0 slivers, 0 specks)
    L_clean = paint_synth_head(V, F)
    p_clean = tmp / "clean.npz"
    np.savez(p_clean, v=V.astype(np.float32), f=F.astype(np.int32), l=L_clean)
    rep_c = tmp / "clean.json"
    sh_c = tmp / "sheets_clean"
    rc, out = run(HERE / "hair_edge_score.py", p_clean, "--palette", pal_p, "--report", rep_c, "--sheet", sh_c)
    jc = json.loads(rep_c.read_text()) if rep_c.is_file() else {}
    hd_c = next(iter(jc.get("models", [{}])[0].get("heads", {}).values()), {})
    sm_c = hd_c.get("summary", {})
    check("clean head: auto head frame detected (D ~ 13 mm)", 10.5 <= hd_c.get("D_mm", 0) <= 15.5,
          f"D={hd_c.get('D_mm')}")
    check("clean head: returns OK (rc=0, 0 notches, 0 slivers, 0 specks)",
          rc == 0 and not jc.get("warn") and sm_c.get("notches") == 0 and sm_c.get("slivers") == 0 and sm_c.get("specks") == 0,
          f"rc={rc} sm={sm_c}")
    check("clean head: marked 4-yaw render PNG written",
          (sh_c / "clean_head_1_hair_edge.png").is_file())

    # 2. Jagged sawtooth hairline -> WARN (rc 1, hairline flagged, notches > 0, 3D spots near z~32)
    L_jag = paint_synth_head(V, F, jagged_hair=True)
    p_jag = tmp / "jagged.npz"
    np.savez(p_jag, v=V.astype(np.float32), f=F.astype(np.int32), l=L_jag)
    rep_j = tmp / "jagged.json"
    sh_j = tmp / "sheets_jag"
    rc, out = run(HERE / "hair_edge_score.py", p_jag, "--palette", pal_p, "--report", rep_j, "--sheet", sh_j)
    jj = json.loads(rep_j.read_text()) if rep_j.is_file() else {}
    hd_j = next(iter(jj.get("models", [{}])[0].get("heads", {}).values()), {})
    sm_j = hd_j.get("summary", {})
    check("jagged hairline: returns WARN (rc=1) and flags hairline zone",
          rc == 1 and jj.get("warn") and "hairline" in hd_j.get("warn_zones", []),
          f"rc={rc} warn_zones={hd_j.get('warn_zones')} notches={sm_j.get('notches')} wig={sm_j.get('wiggle')}")
    check("jagged hairline: detects teeth > 0.15 mm and emits 3D forehead spots",
          sm_j.get("notches", 0) >= 6 and any(s["kind"] == "notch" and s["at"][2] > 29.0 for s in hd_j.get("spots", [])),
          f"notches={sm_j.get('notches')} spots={len(hd_j.get('spots', []))}")

    # 3. Planted specks + thin sliver -> caught by slivers & specks
    L_sp = paint_synth_head(V, F, plant_specks=True, plant_sliver=True)
    p_sp = tmp / "specks.npz"
    np.savez(p_sp, v=V.astype(np.float32), f=F.astype(np.int32), l=L_sp)
    rep_s = tmp / "specks.json"
    rc, out = run(HERE / "hair_edge_score.py", p_sp, "--palette", pal_p, "--report", rep_s, "--no-render")
    js = json.loads(rep_s.read_text()) if rep_s.is_file() else {}
    hd_s = next(iter(js.get("models", [{}])[0].get("heads", {}).values()), {})
    sm_s = hd_s.get("summary", {})
    check("planted specks + sliver: returns WARN with specks >= 3 and sliver >= 1",
          rc == 1 and sm_s.get("specks", 0) >= 3 and sm_s.get("slivers", 0) >= 1,
          f"specks={sm_s.get('specks')} slivers={sm_s.get('slivers')}")

    # 4. Glasses auto-detection: clean hairline + black glasses bridge -> has_glasses=True, stays OK
    L_gl = paint_synth_head(V, F, add_glasses=True)
    p_gl = tmp / "glasses.npz"
    np.savez(p_gl, v=V.astype(np.float32), f=F.astype(np.int32), l=L_gl)
    rep_g = tmp / "glasses.json"
    rc, out = run(HERE / "hair_edge_score.py", p_gl, "--palette", pal_p, "--report", rep_g, "--no-render")
    jg = json.loads(rep_g.read_text()) if rep_g.is_file() else {}
    hd_g = next(iter(jg.get("models", [{}])[0].get("heads", {}).values()), {})
    check("glasses wearer: auto-detected and clean hairline stays OK",
          rc == 0 and hd_g.get("has_glasses") is True and not jg.get("warn"),
          f"rc={rc} has_glasses={hd_g.get('has_glasses')} warn_zones={hd_g.get('warn_zones')}")

    # 5. fig.py gate WARN integration (WARN prints & writes status='WARN', pass=True -> does NOT fail gate!)
    jd = tmp / "job"
    rc_i, _ = run(HERE / "fig.py", "init", jd, "--product", "figure", "--style", "pixar")
    job_y = jd / "JOB.yaml"
    # Minimal valid palette matching HEX
    job_y.write_text(
        "job: selftest-hair\nproduct: figure\nstyle: pixar\nheight_mm: 130\n"
        "palette:\n  skin: Apricot\n  black: Black\n  white: Pure White\n  gold: Yellow\n"
        "people:\n  - id: p1\n    objects:\n      skin: skin\n      hair: black\n      eyes: {style: pixar}\n",
        encoding="utf-8",
    )
    (jd / "circles.json").write_text(json.dumps({"palette": {"skin": HEX[0], "black": HEX[1], "white": HEX[2]}, "fixtures": []}))
    (jd / "objects.json").write_text(json.dumps({"palette": {"skin": HEX[0], "black": HEX[1], "white": HEX[2]}, "objects": []}))

    for tag, npz_p, expect_status in (("clean", p_clean, "PASS"), ("jagged", p_jag, "WARN")):
        mf = tmp / f"{tag}.3mf"
        L_arr = np.load(npz_p)["l"]
        codes = [mesh3mf.PAINT_CODES[int(k)] for k in L_arr]
        mesh3mf.write_bambu_project(str(mf), [(V.astype(np.float32), F.astype(np.int32), codes)], HEX, name=tag)
        grep = tmp / f"gate_{tag}.json"
        rc_g, out_g = run(HERE / "fig.py", "gate", job_y, mf, "--npz", npz_p, "--report", grep, "--jobs", "2")
        rows = json.loads(grep.read_text()) if grep.is_file() else []
        he_rows = [r for r in rows if r["check"].startswith("hair_edge")]
        ok_row = bool(he_rows and he_rows[0].get("status") == expect_status and he_rows[0].get("pass") is True)
        check(f"fig.py gate ({tag}): hair_edge reports {expect_status} with pass=True",
              ok_row and (f"{expect_status}  hair_edge" in out_g),
              f"row={he_rows[0] if he_rows else None}")

    n_ok = sum(RESULTS)
    print(f"\nselftest_hair_edge: {n_ok}/{len(RESULTS)} passed ({len(RESULTS) - n_ok} failed)")
    return 0 if n_ok == len(RESULTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
