#!/usr/bin/env python3
"""Offline selftests for scripts/face_trace_gemini.py (Gemini round 4 copy of face_trace.py) and scripts/face_bench.py (no external meshes required)."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import face_bench as FB  # noqa: E402
import face_trace_gemini as FT  # noqa: E402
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


def _write_colored_glb(path: Path, vertices: np.ndarray, faces: np.ndarray, colors_u8: np.ndarray):
    """Write a tiny glTF 2.0 GLB with POSITION + COLOR_0 (uint8 normalized) for offline RGB tests."""
    import json, struct

    def pad4(b):
        return b + b"\x00" * ((4 - len(b) % 4) % 4)

    V = np.asarray(vertices, np.float32)
    F = np.asarray(faces, np.uint32).ravel()
    C = np.asarray(colors_u8, np.uint8)
    blobs = [V.tobytes(), F.tobytes(), C.tobytes()]
    offs, cur = [], 0
    for b in blobs:
        offs.append(cur)
        cur += len(pad4(b))
    binary = b"".join(pad4(b) for b in blobs)
    gltf = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "COLOR_0": 2}, "indices": 1, "mode": 4}]}],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": int(len(V)), "type": "VEC3",
             "min": V.min(0).tolist(), "max": V.max(0).tolist()},
            {"bufferView": 1, "componentType": 5125, "count": int(F.size), "type": "SCALAR"},
            {"bufferView": 2, "componentType": 5121, "normalized": True, "count": int(len(C)), "type": "VEC3"},
        ],
        "bufferViews": [
            {"buffer": 0, "byteOffset": offs[0], "byteLength": len(blobs[0])},
            {"buffer": 0, "byteOffset": offs[1], "byteLength": len(blobs[1])},
            {"buffer": 0, "byteOffset": offs[2], "byteLength": len(blobs[2])},
        ],
        "buffers": [{"byteLength": len(binary)}],
    }
    js = json.dumps(gltf).encode("utf-8")
    js += b" " * ((4 - len(js) % 4) % 4)
    total = 12 + 8 + len(js) + 8 + len(binary)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(binary), 0x004E4942) + binary)


def test_rgb_auto_resolution_and_hard_error():
    print("\n7. EXP-G5 automatic RGB resolution (sibling, parent npz, Y-up GLB) & hard-error guard")
    import tempfile

    V, F = _closed_box_mesh(nx=10, ny=10, wx=20.0, wy=30.0, wz=10.0)
    V[:, 2] -= V[:, 2].min()  # Z in [0, 30]
    L = np.zeros(len(F), np.uint8)
    par = np.arange(len(F), dtype=np.int32)
    # Deterministic non-trivial RGB by face X/Z
    cen = V[F].mean(1)
    rgb_gt = np.column_stack([
        np.where(cen[:, 0] > 0, 220, 40),
        np.where(cen[:, 2] > 15, 180, 60),
        np.full(len(F), 120),
    ]).astype(np.uint8)

    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        # Case A: Standalone npz with NO rgb, NO sibling face_rgb.npy, NO GLB -> hard error!
        iso = tdir / "isolated" / "mesh.npz"
        iso.parent.mkdir(parents=True, exist_ok=True)
        np.savez(iso, v=V.astype(np.float32), f=F.astype(np.int32), l=L)
        rc = FT.main([
            str(iso), str(tdir / "isolated" / "out.npz"),
            "--palette", "#E6BAA8,#0E0E10,#FFFFFF", "--names", "skin,black,white",
        ])
        check(rc != 0, f"CLI without --rgb and no RGB source returns hard error (rc={rc})")

        raised = False
        try:
            FT.run_face_trace(V, F, L, ["#E6BAA8", "#0E0E10", "#FFFFFF"], ["skin", "black", "white"], face_rgb=None)
        except ValueError:
            raised = True
        check(raised, "run_face_trace(face_rgb=None) raises ValueError unless allow_no_rgb=True")

        # Case B: Sibling face_rgb.npy auto-discovered -> identical to explicit --rgb!
        cdir = tdir / "job1" / "color"
        cdir.mkdir(parents=True, exist_ok=True)
        p_npz = cdir / "printable.npz"
        p_rgb = cdir / "face_rgb.npy"
        np.savez(p_npz, v=V.astype(np.float32), f=F.astype(np.int32), l=L)
        np.save(p_rgb, rgb_gt)
        with np.load(p_npz) as z1:
            rgb_exp, _, src_exp = FT.resolve_face_rgb(p_npz, z1, V, F, par, rgb_path=p_rgb)
            rgb_auto, _, src_auto = FT.resolve_face_rgb(p_npz, z1, V, F, par)
        check(np.array_equal(rgb_exp, rgb_auto) and "auto_file" in src_auto,
              f"Sibling face_rgb.npy auto-discovered identically ({src_auto})")

        # Case C: Parent printable.npz['rgb'] auto-discovered from color/whole/final.npz!
        wdir = tdir / "job2" / "color" / "whole"
        wdir.mkdir(parents=True, exist_ok=True)
        np.savez(tdir / "job2" / "color" / "printable.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=L, rgb=rgb_gt)
        p_whole = wdir / "final.npz"
        np.savez(p_whole, v=V.astype(np.float32), f=F.astype(np.int32), l=L, parent=par)
        with np.load(p_whole) as zw:
            rgb_par, _, src_par = FT.resolve_face_rgb(p_whole, zw, V, F, par)
        check(np.array_equal(rgb_gt, rgb_par) and "auto_npz" in src_par,
              f"Parent printable.npz['rgb'] auto-discovered ({src_par})")

        # Case D: Auto-discovered Y-up glTF GLB in models/job_textured.glb (no face_rgb.npy, no embedded rgb!)
        gdir = tdir / "job3"
        (gdir / "color").mkdir(parents=True, exist_ok=True)
        p_gnpz = gdir / "color" / "printable.npz"
        np.savez(p_gnpz, v=V.astype(np.float32), f=F.astype(np.int32), l=L)
        # Convert Z-up V to glTF Y-up normalized to [-1, 1] (inverse of to_z_up(up=1): (x, y, z)_zup -> (x, z, -y)_yup)
        V_yup = np.column_stack([V[:, 0], V[:, 2], -V[:, 1]]) / 30.0
        C_vert = np.column_stack([
            np.where(V[:, 0] > 0, 220, 40),
            np.where(V[:, 2] > 15, 180, 60),
            np.full(len(V), 120),
        ]).astype(np.uint8)
        _write_colored_glb(gdir / "models" / "fig_textured.glb", V_yup, F, C_vert)
        with np.load(p_gnpz) as zg:
            rgb_glb, _, src_glb = FT.resolve_face_rgb(p_gnpz, zg, V, F, par)
        match_rate = float((np.abs(rgb_glb.astype(int) - rgb_gt.astype(int)).max(1) < 20).mean())
        check("auto_glb" in src_glb and match_rate > 0.90,
              f"Y-up textured GLB auto-aligned and sampled ({src_glb}, match={match_rate:.3f})")

    # Case E: Defense-in-depth when tex=None in _trace_one_eye_opening (must NOT hollow-cut black iris!)
    D = 14.0; half = 0.56 * D; ppm = 30.0; W = int(round(2 * half * ppm))
    yy, xx = np.mgrid[0:W, 0:W]
    a = (xx + 0.5) / ppm - half; b = half - (yy + 0.5) / ppm
    in_almond = (a / 3.5) ** 2 + (b / 2.3) ** 2 < 1.0
    Hm = np.where(in_almond, 0.0, 0.8).astype(np.float32)
    lab = np.where(in_almond, 2, 0).astype(np.int16)
    lab[(a * a + b * b) < 1.5 * 1.5] = 1
    O_nol, _ = FT._trace_one_eye_opening(
        Hm, None, lab, None, np.zeros(3), np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), np.array([0, -1.0, 0]),
        half, ppm, D, "pixar", 2, 1, 0,
    )
    iou_nol = float((O_nol & in_almond).sum()) / float((O_nol | in_almond).sum())
    check(iou_nol > 0.85, f"Label-only eye min-cut preserves full almond + black iris (IoU={iou_nol:.3f})")


def _synth_head_mesh(D=14.0, n_th=128, n_phi=96, bump_fn=None):
    """Watertight head ellipsoid centered near c_cyl=(0, 0.65*D, 0), facing -Y with outward normals."""
    R_xy = 0.88 * D
    R_z = 1.68 * D
    z_off = -0.15 * D  # spans v in [-1.83*D, +1.53*D] like a real head!
    c_cyl = np.array([0.0, 0.65 * D, 0.0], np.float64)
    verts = [[0.0, 0.0, z_off + R_z]]  # 0 = north pole
    for ip in range(1, n_phi):
        phi = math.pi * ip / n_phi
        v_z = z_off + R_z * math.cos(phi)
        r_ring = R_xy * math.sin(phi)
        for it in range(n_th):
            th = -math.pi + 2.0 * math.pi * it / n_th
            verts.append([r_ring * math.sin(th), -r_ring * math.cos(th), v_z])
    south = len(verts)
    verts.append([0.0, 0.0, z_off - R_z])
    V = np.asarray(verts, np.float64)
    if bump_fn is not None:
        r_xy = np.hypot(V[:, 0], -V[:, 1])
        th_deg = np.degrees(np.arctan2(V[:, 0], -V[:, 1]))
        v_val = V[:, 2]
        dr = bump_fn(th_deg, v_val, r_xy, D)
        # Outward cylindrical-ellipsoid normal
        nrm = np.column_stack([V[:, 0] / (R_xy * R_xy), V[:, 1] / (R_xy * R_xy), (V[:, 2] - z_off) / (R_z * R_z)])
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
        V = V + dr[:, None] * nrm
    V = V + c_cyl[None]

    faces = []
    # Outward-facing winding (right x up = -Y outward front!)
    for it in range(n_th):
        a = 1 + it
        b = 1 + (it + 1) % n_th
        faces.append([0, a, b])
    for ip in range(n_phi - 2):
        r0 = 1 + ip * n_th
        r1 = r0 + n_th
        for it in range(n_th):
            jn = (it + 1) % n_th
            faces.append([r0 + it, r1 + jn, r0 + jn])
            faces.append([r0 + it, r1 + it, r1 + jn])
    last_r = 1 + (n_phi - 2) * n_th
    for it in range(n_th):
        a = last_r + it
        b = last_r + (it + 1) % n_th
        faces.append([south, b, a])
    F = np.asarray(faces, np.int64)
    # Surface radius at v = 0
    r_front = R_xy * math.sqrt(max(1.0 - (z_off / R_z) ** 2, 0.25))
    hd = {
        "origin": c_cyl + np.array([0.0, -r_front, 0.0]),
        "right": np.array([1.0, 0.0, 0.0]),
        "up": np.array([0.0, 0.0, 1.0]),
        "normal": np.array([0.0, -1.0, 0.0]),
        "interocular_mm": float(D),
        "eye_l_3d": c_cyl + np.array([-0.46 * D, -math.sqrt(max(r_front**2 - (0.46 * D)**2, 1.0)), 0.0]),
        "eye_r_3d": c_cyl + np.array([0.46 * D, -math.sqrt(max(r_front**2 - (0.46 * D)**2, 1.0)), 0.0]),
    }
    return V, F, hd, c_cyl


def test_beard_and_clean_shaven_stage():
    print("\n8. EXP-G6 sculpted cylindrical beard stage & clean-shaven no-op guard")
    D = 14.0

    def beard_bump(th, v, r_xy, D_):
        # Smooth sculpted clay beard pad (realistic bevelled clay, not a 1-vertex binary cliff!)
        t_ch = np.clip((np.abs(th) - 24.0) / 60.0, 0.0, 1.0)
        v_top = -0.58 * D_ + 0.36 * D_ * (t_ch ** 1.6)
        lip_r = np.sqrt((th / 20.0) ** 2 + ((v + 0.80 * D_) / (0.11 * D_)) ** 2)
        b_top = np.clip((v_top - v) / (0.04 * D_), 0.0, 1.0)
        b_side = np.clip((86.0 - np.abs(th)) / 4.0, 0.0, 1.0)
        b_bot = np.clip((v + 1.32 * D_) / (0.04 * D_), 0.0, 1.0)
        b_lip = np.clip((lip_r - 1.0) / 0.15, 0.0, 1.0)
        beard_h = 0.55 * b_top * b_side * b_bot * b_lip
        nose = (np.abs(th) < 12.0) & (v > -0.50 * D_) & (v < -0.25 * D_)
        ear = (np.abs(th) > 92.0) & (np.abs(th) < 108.0) & (v > -0.55 * D_) & (v < 0.20 * D_)
        slit = (np.abs(th) < 22.0) & (np.abs(v + 0.74 * D_) < 0.03 * D_)
        return beard_h + np.where(nose, 1.4, 0.0) + np.where(ear, 1.5, 0.0) - np.where(slit, 0.35, 0.0)

    # Case A: Bearded head with chin skin hole, cheek stubble dot, and purple collar!
    V, F, hd, c_cyl = _synth_head_mesh(D=D, bump_fn=beard_bump)
    cen = V[F].mean(1)
    q = cen - c_cyl[None]
    th = np.degrees(np.arctan2(q[:, 0], -q[:, 1]))
    vv = q[:, 2]
    t_ch = np.clip((np.abs(th) - 24.0) / 60.0, 0.0, 1.0)
    v_top = -0.58 * D + 0.36 * D * (t_ch ** 1.6)
    lip_oval = ((th / 20.0) ** 2 + ((vv + 0.80 * D) / (0.11 * D)) ** 2) < 1.0
    in_beard = (np.abs(th) < 86.0) & (vv < v_top) & (vv > -1.32 * D) & (~lip_oval)
    collar = vv <= -1.32 * D
    # Realistic sideburn connecting hair cap down to the beard (no artificial 90-deg cliff at |th|=86!)
    top_hair = (vv > 0.68 * D) | ((np.abs(th) >= 72.0) & (np.abs(th) < 88.0) & (vv >= -0.30 * D))

    L = np.zeros(len(F), np.int16)  # 0=skin, 1=black, 2=white, 3=purple
    L[in_beard | top_hair] = 1
    L[collar] = 3
    # Inject a deliberate chin skin hole + cheek stubble speck to verify stage4_beard fixes BOTH!
    chin_hole = (np.abs(th - 12.0) < 6.0) & (np.abs(vv + 1.08 * D) < 0.08 * D)
    cheek_speck = (np.abs(th - 45.0) < 4.0) & (np.abs(vv + 0.45 * D) < 0.05 * D)
    L[chin_hole] = 0
    L[cheek_speck] = 1

    rgb = np.full((len(F), 3), [225, 165, 120], np.uint8)
    rgb[in_beard | top_hair] = [28, 22, 18]
    rgb[collar] = [90, 30, 120]
    # Give chin hole shaded stubble color (like couple groom dimples) so solid chin fill bridges it
    rgb[chin_hole] = [95, 72, 55]

    arrays = {
        "parent": np.arange(len(F), dtype=np.int32), "person": None,
        "prot": np.zeros(len(F), bool), "glasses": np.zeros(len(F), bool),
        "hair": top_hair.copy(), "beard": np.zeros(len(F), bool),
    }
    V2, F2, L2, arr2, rep_b = FT.stage4_beard(
        V, F, L.copy(), arrays, {"p1": hd}, None, rgb, "pixar", 0, 1, 2
    )
    rb = rep_b["p1"]
    _, _, cnt = meshops.unique_edges(F2, len(V2))
    cen2 = V2[F2].mean(1)
    q2 = cen2 - c_cyl[None]
    th2 = np.degrees(np.arctan2(q2[:, 0], -q2[:, 1]))
    vv2 = q2[:, 2]
    check(rb["status"] == "traced", f"Bearded head detected & traced ({rb})")
    check(rb["chin_skin_islands"] == 0, f"Zero chin skin islands after beard stage (got {rb['chin_skin_islands']})")
    check(rb["beard_wiggle_rad_mm"] <= 0.12, f"Beard wiggle <= 0.12 rad/mm (got {rb['beard_wiggle_rad_mm']})")
    # Verify chin hole filled, collar preserved, lower lip skin, watertight
    chin_hole2 = (np.abs(th2 - 12.0) < 5.0) & (np.abs(vv2 + 1.08 * D) < 0.06 * D)
    lip_core2 = (np.abs(th2) < 10.0) & (np.abs(vv2 + 0.80 * D) < 0.04 * D)
    collar2 = vv2 <= -1.36 * D
    check(float((L2[chin_hole2] == 1).mean()) > 0.90, "Chin skin hole filled solid black")
    check(float((L2[lip_core2] == 0).mean()) > 0.85, "Lower lip kept skin (no lip black)")
    check(float((L2[collar2] == 3).mean()) == 1.0, "Collar (purple) 100% untouched by beard")
    check(int((cnt == 1).sum()) == 0 and int((cnt > 2).sum()) == 0, "Beard cut strictly watertight & manifold")

    # Case B: Clean-shaven head -> MUST skip with 0 faces modified!
    Vc, Fc, hdc, _ = _synth_head_mesh(D=D)
    Lc = np.zeros(len(Fc), np.int16)
    cenc = Vc[Fc].mean(1)
    Lc[cenc[:, 2] > 0.68 * D] = 1
    rgbc = np.full((len(Fc), 3), [225, 165, 120], np.uint8)
    rgbc[Lc == 1] = [28, 22, 18]
    arr_c = {
        "parent": np.arange(len(Fc), dtype=np.int32), "person": None,
        "prot": np.zeros(len(Fc), bool), "glasses": np.zeros(len(Fc), bool),
        "hair": (Lc == 1), "beard": np.zeros(len(Fc), bool),
    }
    Vc2, Fc2, Lc2, _, rep_c = FT.stage4_beard(
        Vc, Fc, Lc.copy(), arr_c, {"clean": hdc}, None, rgbc, "pixar", 0, 1, 2
    )
    check(rep_c["clean"]["status"] == "clean_shaven" and np.array_equal(Lc, Lc2) and len(Fc) == len(Fc2),
          f"Clean-shaven head cleanly skipped with 0 changes ({rep_c['clean']})")


def test_hairline_and_glasses_arm_protection():
    print("\n9. EXP-G7 cylindrical temple/cheek hairline & ironclad glasses-arm protection")
    D = 14.0

    def hair_bump(th, v, r_xy, D_):
        in_hair = (v > 0.55 * D_) | ((np.abs(th) > 68.0) & (v > -0.35 * D_))
        ear = (np.abs(th) > 92.0) & (np.abs(th) < 108.0) & (v > -0.55 * D_) & (v < 0.15 * D_)
        gl_arm = (np.abs(th) > 45.0) & (np.abs(th) < 105.0) & (np.abs(v) < 0.10 * D_)
        return np.where(in_hair & (~ear), 1.0, 0.0) + np.where(ear, 1.5, 0.0) + np.where(gl_arm, 1.3, 0.0)

    V, F, hd, c_cyl = _synth_head_mesh(D=D, bump_fn=hair_bump)
    cen = V[F].mean(1)
    q = cen - c_cyl[None]
    th = np.degrees(np.arctan2(q[:, 0], -q[:, 1]))
    vv = q[:, 2]
    ear = (np.abs(th) > 92.0) & (np.abs(th) < 108.0) & (vv > -0.55 * D) & (vv < 0.15 * D)
    gl_arm = (np.abs(th) > 45.0) & (np.abs(th) < 105.0) & (np.abs(vv) < 0.10 * D)
    # Deliberately add a skin hole inside the silver temple hair & a jagged sawtooth notch!
    in_hair = ((vv > 0.55 * D) | ((np.abs(th) > 68.0) & (vv > -0.35 * D))) & (~ear) & (~gl_arm)
    skin_hole = (np.abs(th - 80.0) < 5.0) & (np.abs(vv - 0.35 * D) < 0.08 * D)

    # Palette: 0=skin, 1=black (glasses), 2=white, 3=silver (hair) -> tests non-black hair colour too!
    L = np.zeros(len(F), np.int16)
    L[in_hair] = 3
    L[skin_hole] = 0
    L[gl_arm] = 1

    rgb = np.full((len(F), 3), [225, 165, 120], np.uint8)
    rgb[in_hair | skin_hole] = [165, 165, 170]  # silver hair
    rgb[gl_arm] = [20, 20, 22]                  # black glasses arm

    arrays = {
        "parent": np.arange(len(F), dtype=np.int32), "person": None,
        "prot": np.zeros(len(F), bool), "glasses": gl_arm.copy(),
        "hair": in_hair.copy(), "beard": np.zeros(len(F), bool),
    }
    V2, F2, L2, arr2, rep_h = FT.stage5_hairline(
        V, F, L.copy(), arrays, {"gp": hd}, None, rgb, "pixar", 0, 1, 2
    )
    rh = rep_h["gp"]
    _, _, cnt = meshops.unique_edges(F2, len(V2))
    cen2 = V2[F2].mean(1)
    q2 = cen2 - c_cyl[None]
    th2 = np.degrees(np.arctan2(q2[:, 0], -q2[:, 1]))
    vv2 = q2[:, 2]
    hole2 = (np.abs(th2 - 80.0) < 4.0) & (np.abs(vv2 - 0.35 * D) < 0.06 * D)
    check(rh["status"] == "traced" and rh["hair_label"] == 3, f"Silver hair auto-detected & traced ({rh})")
    check(rh["glasses_touched"] == 0, f"Glasses arms 100% protected (glasses_touched={rh['glasses_touched']})")
    check(float((L2[hole2] == 3).mean()) > 0.85, "Enclosed skin hole inside temple hair filled to silver")
    check(int((cnt == 1).sum()) == 0 and int((cnt > 2).sum()) == 0, "Hairline cut strictly watertight & manifold")


def test_mirrored_smooth_brows():
    print("\n10. EXP-G8 smooth bilaterally-mirrored brow pads in shared head frame")
    D = 14.0

    def brow_bump(th, v, r_xy, D_):
        # Two smooth bevelled clay brow pads above eyes, with an intentional slight asymmetry on the left brow
        rL = np.sqrt(((th + 24.0) / 14.0) ** 2 + ((v - 0.34 * D_) / (0.075 * D_)) ** 2)
        rR = np.sqrt(((th - 24.0) / 15.5) ** 2 + ((v - 0.34 * D_) / (0.085 * D_)) ** 2)
        return 0.75 * np.maximum(np.clip((1.0 - rL) / 0.18, 0.0, 1.0), np.clip((1.0 - rR) / 0.18, 0.0, 1.0))

    V, F, hd, c_cyl = _synth_head_mesh(D=D, bump_fn=brow_bump)
    cen = V[F].mean(1)
    q = cen - c_cyl[None]
    th = np.degrees(np.arctan2(q[:, 0], -q[:, 1]))
    vv = q[:, 2]
    bL = (((th + 24.0) / 14.0) ** 2 + ((vv - 0.34 * D) / (0.075 * D)) ** 2) < 1.0
    bR = (((th - 24.0) / 15.5) ** 2 + ((vv - 0.34 * D) / (0.085 * D)) ** 2) < 1.0
    L = np.where(bL | bR, 1, 0).astype(np.int16)
    rgb = np.full((len(F), 3), [225, 165, 120], np.uint8)
    rgb[bL | bR] = [25, 20, 18]
    arrays = {
        "parent": np.arange(len(F), dtype=np.int32), "person": None,
        "prot": np.zeros(len(F), bool), "glasses": np.zeros(len(F), bool),
        "hair": np.zeros(len(F), bool), "beard": np.zeros(len(F), bool),
    }
    eye_info = {
        "p1": {
            "eye_l": {"c": hd["eye_l_3d"], "top_v_world": hd["eye_l_3d"] + np.array([0.0, 0.0, 0.14 * D]), "ow": 5.0, "oh": 4.0, "lw": 0.5},
            "eye_r": {"c": hd["eye_r_3d"], "top_v_world": hd["eye_r_3d"] + np.array([0.0, 0.0, 0.14 * D]), "ow": 5.0, "oh": 4.0, "lw": 0.5},
        }
    }
    V2, F2, L2, _, rep_br = FT.stage2_brows(
        V, F, L.copy(), arrays, {"p1": hd}, eye_info, None, rgb, "pixar", 0, 1
    )
    rb = rep_br["p1"]
    _, _, cnt = meshops.unique_edges(F2, len(V2))
    check("asym_pct" in rb and rb["asym_pct"] <= 5.0, f"Mirrored brows symmetric (asym_pct={rb.get('asym_pct')}%)")
    check(rb["eye_l"]["wiggle"] <= 0.12 and rb["eye_r"]["wiggle"] <= 0.12,
          f"Mirrored brows smooth wiggle <= 0.12 (L={rb['eye_l']['wiggle']}, R={rb['eye_r']['wiggle']})")
    check(int((cnt == 1).sum()) == 0 and int((cnt > 2).sum()) == 0, "Mirrored brow cut strictly watertight & manifold")


def test_round3_crop_hygiene_parent_and_silver_brows():
    print("\n11. Round 3 watertight crop/splice, stage hygiene, post-split parent RGB, and silver brow colour")
    import speed
    # 11a. Watertight speed.crop + _FREEZE_VERTS_STACK + cut_split + speed.splice
    V, F, hd, c_cyl = _synth_head_mesh(D=14.0)
    L = np.zeros(len(F), np.int16)
    Vs, Fs, fid, vid = speed.crop(V, F, hd["origin"], 12.0)
    keep_outer = np.ones(len(F), bool)
    keep_outer[fid] = False
    used_out = np.zeros(len(V), bool)
    used_out[F[keep_outer].ravel()] = True
    crop_bdr_v = np.flatnonzero(used_out[vid])
    # Scalar plane cutting directly across BOTH interior and crop boundary vertices
    s = (Vs[:, 0] - hd["origin"][0]).astype(np.float64)
    Ls = L[fid].copy()
    FT._FREEZE_VERTS_STACK.append(crop_bdr_v)
    try:
        Vs2, Fs2, arr_out, ncut = FT.cut_split(Vs, Fs, s, [Ls], tmin=0.06)
    finally:
        FT._FREEZE_VERTS_STACK.pop()
    V_sp, F_sp, pf_sp = speed.splice(V, F, {"l": L}, fid, vid, Vs2, Fs2, {"l": arr_out[0]})
    _, _, cnt_sp = meshops.unique_edges(F_sp, len(V_sp))
    check(ncut > 10, f"Cropped cut_split split interior crossing triangles (ncut={ncut})")
    check(int((cnt_sp == 1).sum()) == 0 and int((cnt_sp > 2).sum()) == 0,
          f"Watertight crop/splice with frozen seam vertices (open={int((cnt_sp == 1).sum())}, nm={int((cnt_sp > 2).sum())})")

    # 11b. Stage hygiene (_clean_stage_new_islands): removes newly created unprotected < 1.5 mm2 island, keeps protected!
    cen_h = V[F].mean(1)
    L_pre = np.zeros(len(F), np.int16)
    L_post = L_pre.copy()
    prot = np.zeros(len(F), bool)
    gl = np.zeros(len(F), bool)
    # Create one unprotected ~0.5 mm2 black island & one protected ~0.5 mm2 white catchlight dot inside edited zone
    d_unprot = np.linalg.norm(cen_h - (hd["origin"] + np.array([2.0, -9.0, 2.0]))[None], axis=1)
    d_prot = np.linalg.norm(cen_h - (hd["origin"] + np.array([-2.0, -9.0, 2.0]))[None], axis=1)
    f_unprot = np.argsort(d_unprot)[:6]
    f_prot = np.argsort(d_prot)[:6]
    L_post[f_unprot] = 1
    L_post[f_prot] = 2
    prot[f_prot] = True
    n_swept, isl_pre, isl_post, _, _ = FT._clean_stage_new_islands(
        V, F, L_post, {"_lpre": L_pre, "prot": prot, "glasses": gl}, max_area_mm2=1.5
    )
    check(n_swept >= len(f_unprot) and int((L_post[f_unprot] == 0).sum()) == len(f_unprot),
          f"_clean_stage_new_islands swept unprotected island (swept={n_swept})")
    check(int((L_post[f_prot] == 2).sum()) == len(f_prot),
          "_clean_stage_new_islands preserved protected catchlight 100%")

    # 11c. Post-split parent RGB indexing in detect_head_auto (len(F) > len(face_rgb))
    rgb_base = np.full((len(F) // 2, 3), [225, 165, 120], np.uint8)
    parent_split = (np.arange(len(F), dtype=np.int32) % len(rgb_base)).astype(np.int32)
    err_parent = None
    try:
        FT.detect_head_auto(V, F, L, rgb_base, np.ones(len(F), bool), 0, 1, 2, style="pixar", parent=parent_split)
    except Exception as exc:
        err_parent = exc
    check(err_parent is None, f"detect_head_auto indexes face_rgb via parent on post-split meshes (err={err_parent})")

    # 11d. Silver brow auto-colour preservation (silver hair + silver brows must NEVER get painted black!)
    D = 14.0

    def brow_bump(th, v, r_xy, D_):
        rL = np.sqrt(((th + 24.0) / 14.0) ** 2 + ((v - 0.34 * D_) / (0.075 * D_)) ** 2)
        rR = np.sqrt(((th - 24.0) / 14.0) ** 2 + ((v - 0.34 * D_) / (0.075 * D_)) ** 2)
        return 0.75 * np.maximum(np.clip((1.0 - rL) / 0.18, 0.0, 1.0), np.clip((1.0 - rR) / 0.18, 0.0, 1.0))

    Vb, Fb, hdb, cb = _synth_head_mesh(D=D, bump_fn=brow_bump)
    cenb = Vb[Fb].mean(1)
    qb = cenb - cb[None]
    thb = np.degrees(np.arctan2(qb[:, 0], -qb[:, 1]))
    vvb = qb[:, 2]
    bL = (((thb + 24.0) / 14.0) ** 2 + ((vvb - 0.34 * D) / (0.075 * D)) ** 2) < 1.0
    bR = (((thb - 24.0) / 14.0) ** 2 + ((vvb - 0.34 * D) / (0.075 * D)) ** 2) < 1.0
    top_hair = vvb > 0.70 * D
    Lb = np.where(bL | bR | top_hair, 3, 0).astype(np.int16)  # label 3 = silver!
    rgbb = np.full((len(Fb), 3), [225, 165, 120], np.uint8)
    rgbb[bL | bR | top_hair] = [175, 178, 182]
    arrb = {
        "parent": np.arange(len(Fb), dtype=np.int32), "person": None,
        "prot": np.zeros(len(Fb), bool), "glasses": np.zeros(len(Fb), bool),
        "hair": top_hair.copy(), "beard": np.zeros(len(Fb), bool),
    }
    eib = {
        "gp": {
            "eye_l": {"c": hdb["eye_l_3d"], "top_v_world": hdb["eye_l_3d"] + np.array([0.0, 0.0, 0.14 * D]), "ow": 5.0, "oh": 4.0, "lw": 0.5},
            "eye_r": {"c": hdb["eye_r_3d"], "top_v_world": hdb["eye_r_3d"] + np.array([0.0, 0.0, 0.14 * D]), "ow": 5.0, "oh": 4.0, "lw": 0.5},
        }
    }
    Vb2, Fb2, Lb2, _, _ = FT.stage2_brows(Vb, Fb, Lb.copy(), arrb, {"gp": hdb}, eib, None, rgbb, "pixar", 0, 1)
    check(int((Lb2 == 1).sum()) == 0, f"Silver-haired head gets 0 black faces on silver brows (black={int((Lb2 == 1).sum())})")
    check(int((Lb2 == 3).sum()) > int(top_hair.sum()), "Silver brows traced and painted silver (label 3)")


def test_round4_polish_only_130mm_part():
    import json, tempfile
    print("\n12. Round 4 --polish-only mode for finished 130 mm parts (src/cap/protect preserved, no RGB needed)")
    D = 14.0
    V, F, hd, c_cyl = _synth_head_mesh(D=D)
    cen = V[F].mean(1)
    q = cen - c_cyl[None]
    th = np.degrees(np.arctan2(q[:, 0], -q[:, 1]))
    vv = q[:, 2]

    # Build a synthetic finished 130 mm part: protected white/black eyes, cap at base, sawtooth hairline + speck!
    L = np.zeros(len(F), np.int16)
    eye_l = (np.hypot(th + 24.0, (vv / D) * 55.0) < 12.0)
    eye_r = (np.hypot(th - 24.0, (vv / D) * 55.0) < 12.0)
    iris_l = (np.hypot(th + 24.0, (vv / D) * 55.0) < 5.0)
    iris_r = (np.hypot(th - 24.0, (vv / D) * 55.0) < 5.0)
    L[eye_l | eye_r] = 2
    L[iris_l | iris_r] = 1
    prot = eye_l | eye_r
    cap = vv < -1.85 * D
    # Sawtooth forehead/temple hairline + detached black speck on cheek
    saw = 0.08 * D * np.sin(np.radians(th * 9.0))
    hair = (vv > 0.58 * D + saw) | ((np.abs(th) > 66.0) & (vv > -0.35 * D + saw))
    L[hair & (~prot) & (~cap)] = 1
    speck = (np.abs(th - 45.0) < 2.2) & (np.abs(vv - 0.15 * D) < 0.03 * D) & (~prot)
    L[speck] = 1
    src_arr = (np.arange(len(F), dtype=np.int64) * 3 + 7)

    # Measure pre-polish hairline wiggle
    wig_before = FT._fast_pair_wiggle(V, F, L, np.flatnonzero((vv > 0.35 * D) & (vv < 0.90 * D) & (~prot)), 0, 1)

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        inp = td_p / "part_130.npz"
        out = td_p / "part_130_pol.npz"
        rep_p = td_p / "pol_report.json"
        # Intentionally NO parent, NO rgb!
        np.savez(inp, v=V.astype(np.float64), f=F.astype(np.int32), l=L.astype(np.int16),
                 src=src_arr, cap=cap.astype(bool), protect=prot.astype(bool))
        rc = FT.main([
            str(inp), str(out),
            "--palette", "#E6BAA8,#0E0E10,#FFFFFF",
            "--names", "skin,black,white",
            "--polish-only", "--stages", "beard,hairline",
            "--report", str(rep_p),
        ])
        check(rc == 0, f"--polish-only CLI succeeds without RGB or parent (rc={rc})")
        with np.load(out) as z2:
            z2_files = list(z2.files)
            V2, F2, L2 = z2["v"].copy(), z2["f"].copy(), z2["l"].copy()
            prot2 = z2["protect"].copy()
            cap2 = z2["cap"].copy()
        rep = json.loads(rep_p.read_text(encoding="utf-8"))
        check("src" in z2_files and "cap" in z2_files and "protect" in z2_files,
              f"Output preserves src/cap/protect schema (keys={z2_files})")
        check("parent" not in z2_files, f"No spurious parent added on src-only part (keys={z2_files})")
        check(int(prot2.sum()) == int(prot.sum()) and rep.get("protected_faces_changed") == 0,
              f"Existing protect mask 100% respected (in={int(prot.sum())}, out={int(prot2.sum())}, changed={rep.get('protected_faces_changed')})")
        check(int(cap2.sum()) == int(cap.sum()),
              f"Cap face count preserved (in={int(cap.sum())}, out={int(cap2.sum())})")
        _, _, cnt2 = meshops.unique_edges(F2, len(V2))
        check(int((cnt2 == 1).sum()) == 0 and int((cnt2 > 2).sum()) == 0,
              f"Polish-only output strictly watertight & manifold (open={int((cnt2 == 1).sum())}, nm={int((cnt2 > 2).sum())})")
        cen2 = V2[F2].mean(1)
        vv2 = (cen2 - c_cyl[None])[:, 2]
        wig_after = FT._fast_pair_wiggle(V2, F2, L2, np.flatnonzero((vv2 > 0.35 * D) & (vv2 < 0.90 * D) & (~prot2)), 0, 1)
        check(wig_after < wig_before,
              f"Polish-only smoothed sawtooth hairline (wiggle {wig_before:.3f} -> {wig_after:.3f})")


def main():
    test_cut_split_watertight()
    test_fit_sphere_behind_surface()
    test_eye_opening_mincut()
    test_brow_quadratic_baseline_and_hair_stop()
    test_smooth_cut_3d_overhang_and_micro_cleanup()
    test_face_bench_eye_metrics()
    test_rgb_auto_resolution_and_hard_error()
    test_beard_and_clean_shaven_stage()
    test_hairline_and_glasses_arm_protection()
    test_mirrored_smooth_brows()
    test_round3_crop_hygiene_parent_and_silver_brows()
    test_round4_polish_only_130mm_part()
    print(f"\nselftest_face_trace: {PASS}/{PASS + FAIL} passed ({FAIL} failed)")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
