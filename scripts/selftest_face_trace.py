#!/usr/bin/env python3
"""Offline selftests for scripts/face_trace.py and scripts/face_bench.py (no external meshes required)."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import face_bench as FB  # noqa: E402
import face_trace as FT  # noqa: E402
import meshops  # noqa: E402

PASS = 0
FAIL = 0


def check(cond, msg):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  [PASS] {msg}")
    else:
        FAIL += 1
        print(f"  [FAIL] {msg}")


def _closed_box_mesh(nx=16, ny=16, wx=16.0, wy=16.0, wz=4.0, bump_fn=None):
    """Build a watertight triangulated slab with subdivided front face (-Y) for 3D cut/grow tests."""
    # Front surface at y = -bump_fn(x, z), back at y = +wz, watertight side walls
    xs = np.linspace(-wx / 2, wx / 2, nx)
    zs = np.linspace(-wy / 2, wy / 2, ny)
    gx, gz = np.meshgrid(xs, zs)
    gy = np.zeros_like(gx) if bump_fn is None else -bump_fn(gx, gz)
    # Front vertices: 0 .. nx*ny-1
    Vf = np.column_stack([gx.ravel(), gy.ravel(), gz.ravel()])
    # Back vertices: nx*ny .. 2*nx*ny-1
    Vb = np.column_stack([gx.ravel(), np.full(gx.size, wz), gz.ravel()])
    V = np.vstack([Vf, Vb]).astype(np.float64)
    off = nx * ny
    faces = []
    # Front (-Y normal -> clockwise in XZ -> [a, c, b] or check outward normal)
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            b = a + 1
            c = a + nx
            d = c + 1
            # Front normal should point toward -Y: (b-a) x (c-a) = (+X) x (+Z) = -Y!
            faces.append([a, b, c])
            faces.append([b, d, c])
            # Back normal +Y: reverse winding
            faces.append([off + a, off + c, off + b])
            faces.append([off + b, off + c, off + d])
    # Stitch 4 side borders watertight
    # Bottom (j=0, i=0..nx-2): outward -Z
    for i in range(nx - 1):
        a, b = i, i + 1
        faces.append([a, off + a, b])
        faces.append([b, off + a, off + b])
    # Top (j=ny-1): outward +Z
    for i in range(nx - 1):
        a, b = (ny - 1) * nx + i, (ny - 1) * nx + i + 1
        faces.append([a, b, off + a])
        faces.append([b, off + b, off + a])
    # Left (i=0): outward -X
    for j in range(ny - 1):
        a, c = j * nx, (j + 1) * nx
        faces.append([a, c, off + a])
        faces.append([c, off + c, off + a])
    # Right (i=nx-1): outward +X
    for j in range(ny - 1):
        a, c = j * nx + (nx - 1), (j + 1) * nx + (nx - 1)
        faces.append([a, off + a, c])
        faces.append([c, off + a, off + c])
    return V, np.asarray(faces, np.int64)


def test_cut_split_watertight():
    print("\n1. cut_split watertightness & micro-face prevention")
    V, F = _closed_box_mesh(nx=18, ny=18, wx=12.0, wy=12.0, wz=3.0)
    _, _, cnt0 = meshops.unique_edges(F, len(V))
    check(int((cnt0 == 1).sum()) == 0 and int((cnt0 > 2).sum()) == 0, "synthetic box starts watertight")

    # Circle contour on front face only (back vertices = nan)
    s = np.full(len(V), np.nan, np.float64)
    front = V[:, 1] < 0.5
    s[front] = np.hypot(V[front, 0], V[front, 2]) - 3.2
    L = np.zeros(len(F), np.int16)
    par = np.arange(len(F), dtype=np.int32)
    V2, F2, (L2, par2), ncut = FT.cut_split(V, F, s, [L, par], tmin=0.06)
    _, _, cnt2 = meshops.unique_edges(F2, len(V2))
    _, a2 = meshops.face_normals_areas(V2, F2)
    check(ncut > 20, f"cut_split split crossing triangles (ncut={ncut})")
    check(int((cnt2 == 1).sum()) == 0, f"0 open edges after cut_split (got {int((cnt2==1).sum())})")
    check(int((cnt2 > 2).sum()) == 0, f"0 non-manifold edges after cut_split (got {int((cnt2>2).sum())})")
    check(int((a2 < 1e-8).sum()) == 0, f"0 micro faces after cut_split (got {int((a2<1e-8).sum())})")
    check(len(L2) == len(F2) and len(par2) == len(F2), "face arrays match new face count")


def test_fit_sphere_behind_surface():
    print("\n2. Behind-surface physical eyeball sphere fit (Pixar + flat iris trap + semi-real)")
    eu = np.array([1.0, 0.0, 0.0])
    ev = np.array([0.0, 0.0, 1.0])
    en = np.array([0.0, -1.0, 0.0])
    D = 14.0

    def sample_eye(R_true, flat_iris_r=0.0, span_u=3.6, span_v=2.6):
        c_true = np.array([0.0, R_true, 0.0])  # behind y=0 along -en (+Y)
        us, vs = np.meshgrid(np.linspace(-span_u, span_u, 28), np.linspace(-span_v, span_v, 22))
        us, vs = us.ravel(), vs.ravel()
        keep = (us * us + vs * vs) < (0.88 * R_true) ** 2
        us, vs = us[keep], vs[keep]
        h = np.sqrt(np.maximum(R_true * R_true - us * us - vs * vs, 0.0))
        # Optional flat/slightly recessed iris dome right in the center (the white_tee_jeans trap!)
        P = c_true[None] + np.outer(us, eu) + np.outer(vs, ev) + np.outer(h, en)
        Nv = (P - c_true[None]) / R_true
        if flat_iris_r > 0:
            ir = np.hypot(us, vs) < flat_iris_r
            P[ir, 1] = float(np.median(P[ir, 1])) + 0.05
            Nv[ir] = en
        seed = np.array([0.0, 0.0, 0.0])
        return P, Nv, seed, c_true

    # Case A: Clean Pixar eyeball
    P, Nv, seed, c_true = sample_eye(5.2)
    res = FT._fit_sphere_irls(P, Nv, seed, eu, ev, en, D, style="pixar")
    check(res is not None, "Pixar eyeball sphere found")
    if res is not None:
        check(abs(res["sr"] - 5.2) < 0.15, f"Pixar sphere radius accurate ({res['sr']:.2f} vs 5.20)")
        check((seed - res["sc"]) @ en > 0.2 * D, "Pixar sphere center strictly behind eye surface")

    # Case B: Pixar eyeball with flat central iris dome (v1 inverted here!)
    P2, Nv2, seed2, _ = sample_eye(5.0, flat_iris_r=1.6)
    res2 = FT._fit_sphere_irls(P2, Nv2, seed2, eu, ev, en, D, style="pixar")
    check(res2 is not None, "Pixar eyeball with flat iris dome still recovers sphere")
    if res2 is not None:
        check((seed2 - res2["sc"]) @ en > 0.2 * D, "Sphere never inverts in front of face on flat iris")
        check(abs(res2["sr"] - 5.0) < 0.35, f"Radius accurate despite flat iris ({res2['sr']:.2f} vs 5.00)")

    # Case C: Narrow semi-real eyeball
    P3, Nv3, seed3, _ = sample_eye(4.0, span_u=2.8, span_v=1.1)
    res3 = FT._fit_sphere_irls(P3, Nv3, seed3, eu, ev, en, 12.0, style="semi_real")
    check(res3 is not None, "Semi-real narrow eyeball sphere found")
    if res3 is not None:
        check(abs(res3["sr"] - 4.0) < 0.25, f"Semi-real sphere radius accurate ({res3['sr']:.2f} vs 4.00)")


def test_eye_opening_mincut():
    print("\n3. Eye opening PyMaxflow min-cut (Pixar overhanging lids + iris-ring sclera guard + semi-real)")
    D = 14.0
    half = 0.56 * D
    ppm = 30.0
    W = int(round(2 * half * ppm))
    yy, xx = np.mgrid[0:W, 0:W]
    a = (xx + 0.5) / ppm - half
    b = half - (yy + 0.5) / ppm
    eu, ev, en = np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), np.array([0, -1.0, 0])

    # Almond eye opening: (a/3.6)^2 + (b/2.4)^2 < 1 on sphere R=5.2, overhanging skin lid (+0.9 mm) outside!
    R = 5.2
    in_almond = (a / 3.6) ** 2 + (b / 2.4) ** 2 < 1.0
    rr = np.maximum(R * R - a * a - b * b, 0.25)
    h_ball = -R + np.sqrt(rr)
    Hm = np.where(in_almond, h_ball, h_ball + 0.85).astype(np.float32)
    e_sph = {"sc": np.array([0.0, R, 0.0]), "sr": R, "inliers": 300, "span_D": 0.55}
    lab = np.where(in_almond, 2, 0).astype(np.int16)
    lab[(a * a + b * b) < 1.5 * 1.5] = 1
    O, used_sph = FT._trace_one_eye_opening(Hm, None, lab, e_sph, np.zeros(3), eu, ev, en, half, ppm, D, "pixar", 2, 1, 0)
    iou = float((O & in_almond).sum()) / float((O | in_almond).sum())
    check(used_sph and iou > 0.88, f"Pixar eye min-cut matches almond lid crease (IoU={iou:.3f})")

    # Semi-real narrow opening with dark brow shadow above lid -> must NOT bleed into brow shadow!
    in_sr = (a / 2.9) ** 2 + (b / 0.85) ** 2 < 1.0
    Hm_sr = np.where(in_sr, h_ball, h_ball + 0.65).astype(np.float32)
    tex_sr = np.full((W, W, 3), [190, 145, 125], np.uint8)
    tex_sr[in_sr] = [235, 235, 235]
    tex_sr[in_sr & ((a * a + b * b) < 0.7 * 0.7)] = [25, 20, 20]
    tex_sr[(b > 1.3) & (b < 2.2) & (np.abs(a) < 3.0)] = [30, 25, 25]  # dark brow shadow outside lid!
    O_sr, used_sr = FT._trace_one_eye_opening(Hm_sr, tex_sr, np.zeros((W, W), np.int16), e_sph, np.zeros(3), eu, ev, en, half, ppm, 12.0, "semi_real", 2, 1, 0)
    iou_sr = float((O_sr & in_sr).sum()) / float((O_sr | in_sr).sum())
    check(used_sr and iou_sr > 0.82, f"Semi-real eye min-cut ignores dark brow shadow (IoU={iou_sr:.3f})")


def test_brow_quadratic_baseline_and_hair_stop():
    print("\n4. Quadratic skull-baseline brow plateau (convex forehead sag cancellation + hair stop)")
    D = 14.0
    half = 0.62 * D
    ppm = 30.0
    W = int(round(2 * half * ppm))
    yy, xx = np.mgrid[0:W, 0:W]
    a = (xx + 0.5) / ppm - half
    b = half - (yy + 0.5) / ppm
    # Strongly curved convex forehead skull (R_skull = 18 mm!) + 0.55 mm raised brow pad centered at (0, 0.5)
    skull = -0.028 * (a * a + b * b)
    brow_gt = ((a / 4.2) ** 2 + ((b - 0.6) / 1.15) ** 2) < 1.0
    Hm = (skull + np.where(brow_gt, 0.55, 0.0)).astype(np.float32)
    tex = np.full((W, W, 3), [200, 155, 135], np.uint8)
    tex[brow_gt] = [22, 20, 20]
    lab = np.where(brow_gt, 1, 0).astype(np.int16)
    # Hair mass touching the outer left of the brow (a < -3.8)
    hk_m = a < -3.8
    tex[hk_m] = [20, 20, 20]
    lab[hk_m] = 1
    res = FT._trace_one_brow_plateau(Hm, tex, lab, eye_top_b=-1.8, half=half, ppm=ppm, D=D, black_idx=1, skin_idx=0, style="pixar", hk_m=hk_m)
    check(res is not None, "Quadratic-baseline brow detected on strongly curved convex skull")
    if res is not None:
        gt_nh = brow_gt & (~hk_m)
        iou = float((res["B"] & gt_nh).sum()) / float((res["B"] | gt_nh).sum())
        hair_leak = int((res["B"] & hk_m).sum())
        check(iou > 0.80, f"Zero forehead bloat on curved skull (IoU={iou:.3f}, area={res['area_mm2']:.1f} mm2)")
        check(hair_leak == 0, f"Brow stops strictly at hair_keep border (hair_leak_px={hair_leak})")


def test_smooth_cut_3d_overhang_and_micro_cleanup():
    print("\n5. Smooth 3D overhang cut & micro-sliver cleanup")
    # Synthetic raised brow bump with steep sides on a watertight box
    def brow_bump(x, z):
        r2 = (x / 3.5) ** 2 + (z / 1.2) ** 2
        return np.where(r2 < 1.0, 1.2 * np.maximum(1.0 - r2, 0.0) ** 0.4, 0.0)

    V, F = _closed_box_mesh(nx=26, ny=26, wx=14.0, wy=12.0, wz=3.0, bump_fn=brow_bump)
    cen = V[F].mean(1)
    L = np.zeros(len(F), np.int16)
    front = cen[:, 1] < 0.2
    seed = front & (((cen[:, 0] / 2.6) ** 2 + (cen[:, 2] / 0.85) ** 2) < 1.0)
    L[seed] = 1
    allow = front & (((cen[:, 0] / 4.2) ** 2 + (cen[:, 2] / 2.0) ** 2) < 1.0)
    arrays = {
        "parent": np.arange(len(F), dtype=np.int32),
        "person": None,
        "prot": np.zeros(len(F), bool),
        "glasses": np.zeros(len(F), bool),
        "hair": np.zeros(len(F), bool),
    }
    grown = FT._grow_pad_walls_3d(V, F, L, seed, allow, np.array([0, -1.0, 0]), np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), 1, 0, 14.0)
    check(grown.sum() > 0, f"3D pad-wall grow detects steep bump walls ({int(grown.sum())} faces)")
    V2, F2, L2, arrays, n_painted = FT._smooth_cut_3d_mask(V, F, L, arrays, seed, grown, allow, 1, smooth_iters=3)
    _, _, cnt = meshops.unique_edges(F2, len(V2))
    _, a2 = meshops.face_normals_areas(V2, F2)
    check(int((cnt == 1).sum()) == 0 and int((cnt > 2).sum()) == 0, "Watertight after _smooth_cut_3d_mask")
    check(int((a2 < 1e-8).sum()) == 0, "0 micro faces after _smooth_cut_3d_mask")
    check(n_painted > 0, f"Smooth cut painted overhang faces ({n_painted})")

    # Test micro-sliver cleanup removes 1 tiny triangle speck while keeping a 0.35 mm2 catchlight!
    V3, F3 = _closed_box_mesh(nx=24, ny=24, wx=12.0, wy=12.0, wz=2.0)
    c3 = V3[F3].mean(1)
    L3 = np.zeros(len(F3), np.int16)
    # One tiny single-triangle black speck (~0.12 mm2 -> use finer mesh or max_area_mm2=0.20) + large 1.0 mm2 white dot
    speck_i = int(np.argmin(np.hypot(c3[:, 0] - 2.0, c3[:, 2] - 2.0) + np.where(c3[:, 1] < 0.2, 0.0, 99.0)))
    L3[speck_i] = 1
    big_dot = (c3[:, 1] < 0.2) & (np.hypot(c3[:, 0] + 2.0, c3[:, 2] + 2.0) < 0.9)
    L3[big_dot] = 2
    arr3 = {"person": None, "glasses": np.zeros(len(F3), bool)}
    hd3 = {"p": {"origin": np.array([0.0, 0.0, 0.0]), "interocular_mm": 10.0}}
    n_fix = FT._clean_face_micro_islands(V3, F3, L3, arr3, hd3, None, max_area_mm2=0.20)
    check(n_fix == 1 and L3[speck_i] == 0, f"Micro-sliver cleanup removed isolated tiny speck (fixed={n_fix})")
    check(L3[big_dot].all(), "Micro-sliver cleanup preserved larger catchlight dot")


def test_face_bench_eye_metrics():
    print("\n6. face_bench eye analysis & catchlight circularity filter")
    ppm = 40.0
    W = 240
    lm = np.zeros((W, W), np.int16)
    yy, xx = np.mgrid[0:W, 0:W]
    a = (xx - 120) / ppm
    b = (120 - yy) / ppm
    # Pixar eye with circular catchlight
    lm[(a / 3.2) ** 2 + (b / 2.2) ** 2 < 1.0] = 2
    lm[(a * a + b * b) < 1.4 ** 2] = 1
    lm[((a - 0.5) ** 2 + (b - 0.5) ** 2) < 0.42 ** 2] = 2
    ep = FB._analyse_one_eye(lm, 2, 1, 0, 120.0, 120.0, 14.0 * ppm, ppm, "pixar")
    check(ep["found"] and ep["catchlight_mm2"] >= 0.40 and ep["catchlight_dx"] > 0 and ep["catchlight_dy"] > 0,
          f"Pixar circular catchlight detected (area={ep['catchlight_mm2']}, dx={ep['catchlight_dx']}, dy={ep['catchlight_dy']})")

    # Semi-real eye with NO catchlight (only a tiny thin 1px sliver inside hull -> must NOT count as catchlight!)
    lm2 = np.zeros((W, W), np.int16)
    lm2[(a / 2.8) ** 2 + (b / 0.85) ** 2 < 1.0] = 2
    lm2[(a * a + b * b) < 0.90 ** 2] = 1
    lm2[(np.abs(a) < 0.45) & (np.abs(b - 0.72) < 0.03)] = 2  # thin sliver
    es = FB._analyse_one_eye(lm2, 2, 1, 0, 120.0, 120.0, 12.0 * ppm, ppm, "semi_real")
    check(es["found"] and es["catchlight_mm2"] < 0.05, f"Semi-real thin sliver rejected as catchlight (got {es['catchlight_mm2']})")
    check(FB.fixture_category({"id": "r6.B2", "note": "bride right brow inner end"}) == "face_core", "fixture_category detects brow as face_core")
    check(FB.fixture_category({"id": "r6.G6", "note": "buttons gold"}) == "body", "fixture_category detects buttons as body")


def main():
    test_cut_split_watertight()
    test_fit_sphere_behind_surface()
    test_eye_opening_mincut()
    test_brow_quadratic_baseline_and_hair_stop()
    test_smooth_cut_3d_overhang_and_micro_cleanup()
    test_face_bench_eye_metrics()
    print(f"\nselftest_face_trace: {PASS}/{PASS + FAIL} passed ({FAIL} failed)")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
