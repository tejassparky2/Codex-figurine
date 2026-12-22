#!/usr/bin/env python3
"""Offline tests for the Workflow V2 tools in pipeline/ (no keys, no network, no customer data).

    python scripts/selftest_pipeline.py            # all steps
    python scripts/selftest_pipeline.py circles    # one group: circles | objects | contact | job | intake

Each case plants a defect class the owner circled (ragged edge, speck, wrong colour, missing object) and asserts
the tool fails it, next to a clean control that must pass.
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
import mesh3mf  # noqa: E402
from pipeline import boundary as B  # noqa: E402
from pipeline import fixtures as FX  # noqa: E402
from pipeline import model as MD  # noqa: E402
from pipeline.camera import Camera, first_hit  # noqa: E402

PY = sys.executable
RESULTS = []
HEX = ["#DEA485", "#141414", "#F4F4F2", "#7FB2E5"]
NAMES = {"skin": ["#DEA485", "#E6BAA8"], "black": "#141414", "white": "#F4F4F2", "lblue": "#7FB2E5"}


def check(name, cond, detail=""):
    RESULTS.append(bool(cond))
    print(f"  {'ok  ' if cond else 'FAIL'}  {name:<58} {detail}")


def _raises(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def run(*args):
    r = subprocess.run([PY, *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def sphere(r=20.0, n=160):
    """UV sphere standing on z = 0 (rings are lines of latitude, so a z threshold gives a clean boundary)."""
    th = np.linspace(0, np.pi, n + 1)
    ph = np.linspace(0, 2 * np.pi, 2 * n, endpoint=False)
    V = [[0, 0, r]]
    for t in th[1:-1]:
        for p in ph:
            V.append([r * np.sin(t) * np.cos(p), r * np.sin(t) * np.sin(p), r * np.cos(t)])
    V.append([0, 0, -r])
    V = np.array(V) + [0, 0, r]
    m = 2 * n
    F = [[0, 1 + j, 1 + (j + 1) % m] for j in range(m)]
    for i in range(n - 2):
        a, b = 1 + i * m, 1 + (i + 1) * m
        for j in range(m):
            F += [[a + j, b + j, b + (j + 1) % m], [a + j, b + (j + 1) % m, a + (j + 1) % m]]
    last, a = len(V) - 1, 1 + (n - 2) * m
    F += [[a + j, last, a + (j + 1) % m] for j in range(m)]
    return V.astype(np.float32), np.array(F, np.int32)


def write_3mf(path, V, F, L, hexes=HEX):
    codes = [mesh3mf.PAINT_CODES[int(k)] for k in L]
    mesh3mf.write_bambu_project(str(path), [(V, F, codes)], hexes, name="selftest")


def fixture(fid, at, radius, expect, view_dir=(0, 1, 0)):
    return {"id": fid, "at": list(map(float, at)), "radius": radius, "view_dir": list(view_dir), "expect": expect}


# ------------------------------------------------------------------ step 1 ---
def test_circles(tmp):
    print("circles: fixtures on the exported 3MF")
    V, F = sphere()
    c = V[F].mean(1)
    front = np.array([0.0, -20.0, 20.0])                       # the point of the sphere nearest the front camera
    # clean: black above the equator ring (mesh-aligned), skin below
    L_clean = (c[:, 2] > 20.0).astype(np.int16)
    # sawtooth: the same split by a plane tilted 35 deg across the rings, decided per triangle
    nrm = np.array([np.sin(np.deg2rad(35)), 0.0, np.cos(np.deg2rad(35))])
    L_saw = (((c - [0, 0, 20.0]) @ nrm) > 0).astype(np.int16)
    # specks: clean + a few stray black triangles in the skin near the front point
    L_speck = L_clean.copy()
    near = np.flatnonzero((np.linalg.norm(c - (front + [0, 0, -2.0]), axis=1) < 1.5) & (L_clean == 0))
    L_speck[near[::7]] = 1
    # wrong region: a white patch on the skin
    L_wrong = L_clean.copy()
    L_wrong[np.linalg.norm(c - (front + [3.0, 0.3, -3.0]), axis=1) < 1.2] = 2

    files = {}
    for nm, L in (("clean", L_clean), ("saw", L_saw), ("speck", L_speck), ("wrong", L_wrong)):
        files[nm] = tmp / f"{nm}.3mf"
        write_3mf(files[nm], V, F, L)
        np.savez(tmp / f"{nm}.npz", v=V, f=F, l=L.astype(np.uint8))

    m = MD.load(files["clean"])
    check("3MF read back: faces, palette, labels", m.nf == len(F) and m.hexes == HEX and np.array_equal(m.L, L_clean),
          f"{m.nf} faces")
    rb = MD.readback(m, tmp / "clean.npz")
    check("readback: export == working labels", rb["ok"], str(rb["label_mismatches"]))
    rb2 = MD.readback(MD.load(files["speck"]), tmp / "clean.npz")
    check("readback: a changed label is caught", not rb2["ok"] and rb2["label_mismatches"] > 0,
          f"{rb2['label_mismatches']} mismatches")
    Vm = V.copy(); Vm[int(F[0, 0])] += [0.75, 0.0, 0.0]          # Dot audit: one vertex moved, indices unchanged
    np.savez(tmp / "moved.npz", v=Vm, f=F, l=L_clean.astype(np.uint8))
    rb3 = MD.readback(MD.load(files["clean"]), tmp / "moved.npz")
    check("readback: a vertex moved 0.75 mm is caught", not rb3["ok"] and not rb3["vertices_match"],
          f"max move {rb3['max_vertex_move_mm']} mm")

    fb = fixture("edge", front, 4.0, {"kind": "clean_boundary", "colours": ["skin", "black"], "max_islands": 0})
    r = FX.check_one(MD.load(files["clean"]), fb, NAMES)
    b = r.get("boundaries", {}).get("skin|black", {})
    check("clean_boundary PASS on a designed edge", r["status"] == "PASS",
          f"rms {b.get('rms_mm')} wiggle {b.get('wiggle')}")
    r = FX.check_one(MD.load(files["saw"]), fb, NAMES)
    b = r.get("boundaries", {}).get("skin|black", {})
    check("clean_boundary FAIL on triangle sawtooth", r["status"] == "FAIL" and "ragged" in r["detail"],
          f"rms {b.get('rms_mm')} wiggle {b.get('wiggle')}")
    r = FX.check_one(MD.load(files["speck"]), fb, NAMES)
    check("clean_boundary FAIL on specks", r["status"] == "FAIL" and r.get("islands", 0) > 0, r["detail"][:60])
    r = FX.check_one(MD.load(files["wrong"]), fb, NAMES)
    check("clean_boundary FAIL on a foreign colour patch", r["status"] == "FAIL", r["detail"][:60])

    fc = fixture("skin_spot", front + [0, 0.3, -5.0], 1.5, {"kind": "colour", "colour": "skin", "min_share": 0.98})
    check("colour PASS (slicer hex differs from preview hex)", FX.check_one(MD.load(files["clean"]), fc, NAMES)["status"] == "PASS")
    fn = fixture("no_white", front + [3.0, 0.3, -3.0], 2.0, {"kind": "not", "colour": "white", "max_mm2": 0.05})
    check("not PASS when the colour is absent", FX.check_one(MD.load(files["clean"]), fn, NAMES)["status"] == "PASS")
    check("not FAIL on the planted patch", FX.check_one(MD.load(files["wrong"]), fn, NAMES)["status"] == "FAIL")
    far = fixture("elsewhere", [200, 0, 0], 2.0, {"kind": "colour", "colour": "skin"})
    check("a fixture with no surface is ABSENT", FX.check_one(MD.load(files["clean"]), far, NAMES)["status"] == "ABSENT")
    back = fixture("back_side", front, 4.0, {"kind": "colour", "colour": "skin"}, view_dir=(0, -1, 0))
    check("view_dir: faces turned away are not judged", FX.check_one(MD.load(files["clean"]), back, NAMES)["status"] == "ABSENT")

    circ = tmp / "circles.json"
    FX.save({"job": "selftest", "palette": NAMES, "fixtures": [fb, fc, fn]}, circ)
    rc, out = run(HERE / "circles.py", "check", files["clean"], "--circles", circ)
    check("CLI check: exit 0 on the clean export", rc == 0, out.strip().splitlines()[-1][:50])
    rc, out = run(HERE / "circles.py", "check", files["saw"], "--circles", circ, "--report", tmp / "rep.json")
    rep = json.loads((tmp / "rep.json").read_text()) if (tmp / "rep.json").is_file() else {}
    check("CLI check: exit 1 on the ragged export + report", rc == 1 and rep.get("status") == "FAIL")
    rc, out = run(HERE / "circles.py", "check", tmp / "wrong.npz", "--palette", ",".join(HEX), "--circles", circ)
    check("CLI check: works on a working .npz too", rc == 1 and "no_white" in out)
    FX.save({"job": "selftest", "palette": NAMES, "fixtures": [fc, far]}, tmp / "c2.json")
    rc, out = run(HERE / "circles.py", "check", files["clean"], "--circles", tmp / "c2.json")
    check("CLI check: absent in every file = FAIL", rc == 1 and "ABSENT" in out)
    FX.save({"job": "selftest", "palette": NAMES, "fixtures": [fixture("t", front, 2.0, {"kind": "todo"})]}, tmp / "c3.json")
    rc, out = run(HERE / "circles.py", "check", files["clean"], "--circles", tmp / "c3.json")
    check("CLI check: a todo fixture fails on purpose", rc == 1)
    rc, out = run(HERE / "circles.py", "readback", files["clean"], "--npz", tmp / "clean.npz")
    check("CLI readback", rc == 0)

    # boundary measure on plain curves: a circle (designed) vs a wavy edge (texture guess)
    t = np.linspace(0, 2 * np.pi, 400)
    circle = np.stack([3 * np.cos(t), 3 * np.sin(t), 0 * t], 1)
    ln, rms, ta, tn = B.chain_stats(circle, np.array([0, 0, 1.0]), True)
    wig_c = max(ta - tn, 0) / ln
    x = np.linspace(0, 20, 800)
    wavy = np.stack([x, 0.25 * np.sin(2 * np.pi * x / 2.0), 0 * x], 1)
    ln2, rms2, ta2, tn2 = B.chain_stats(wavy, np.array([0, 0, 1.0]), False)
    wig_w = max(ta2 - tn2, 0) / ln2
    check("wiggle: a 3 mm circle is smooth", wig_c < 0.1 and rms < B.RAGGED["rms_mm"], f"wiggle {wig_c:.3f} rms {rms:.3f}")
    check("wiggle: a 0.25 mm / 2 mm wave is ragged", wig_w > B.RAGGED["wiggle"], f"wiggle {wig_w:.2f} rms {rms2:.3f}")

    # camera: pixel -> 3D point -> pixel
    cam = Camera.framed(V, 0.0, (-12, 12, 8, 32), name="t")
    px = np.array([[700.0, 420.0], [900.0, 610.0]])
    d = cam.rays(px)
    fid, dist = first_hit(V, F, cam.eye, d)
    P = np.asarray(cam.eye)[None] + d * dist[:, None]
    back_px = cam.project(P)[:, :2]
    check("camera: ray -> hit -> project returns the pixel", (fid >= 0).all() and np.abs(back_px - px).max() < 0.01,
          f"{np.abs(back_px - px).max():.4f} px")
    check("camera: hits lie on the sphere", np.abs(np.linalg.norm(P - [0, 0, 20.0], axis=1) - 20).max() < 0.02)
    cam.save(tmp / "cam.json")
    check("camera: sidecar round trip", Camera.load(tmp / "cam.json").eye == cam.eye)

    # GPU parts: render, ids, add, from-screenshot
    try:
        import cv2
        from pipeline.render import Renderer
        Lr = L_clean.copy()                                     # give the picture some features to register on
        rng = np.random.default_rng(3)
        for _ in range(60):
            p = rng.normal(size=3); p = p / np.linalg.norm(p) * 20 + [0, 0, 20]
            Lr[np.linalg.norm(c - p, axis=1) < rng.uniform(1.0, 3.0)] = rng.integers(0, 4)
        np.savez(tmp / "tex.npz", v=V, f=F, l=Lr.astype(np.uint8))
        mt = MD.load(tmp / "tex.npz", HEX)
        R = Renderer(mt)
    except Exception as e:  # noqa: BLE001
        print(f"  skip  GPU render tests ({type(e).__name__}: {e})")
        return
    cam2 = Camera.framed(V, 0.0, (-16, 16, 4, 36), name="t")
    ids = R.ids(cam2)
    fid2, _ = first_hit(V, F, cam2.eye, cam2.rays([[800, 500]]))
    check("render: face-id buffer agrees with ray casting", ids[500, 800] == fid2[0] or
          np.linalg.norm(c[ids[500, 800]] - c[fid2[0]]) < 0.6, f"{ids[500, 800]} vs {fid2[0]}")
    rc, out = run(HERE / "circles.py", "render", tmp / "tex.npz", "--palette", ",".join(HEX), "-o", tmp / "rv",
                  "--view", "t", 0, -16, 16, 4, 36)
    ref = tmp / "rv" / "t.png"
    check("CLI render writes the image and its camera", rc == 0 and ref.is_file() and Path(str(ref) + ".cam.json").is_file())
    truth_px = (900.0, 430.0)
    rc, out = run(HERE / "circles.py", "add", "--model", tmp / "tex.npz", "--palette", ",".join(HEX), "--cam",
                  str(ref) + ".cam.json", "--px", *truth_px, "--r-px", 40, "--circles", tmp / "c4.json", "--id", "a1",
                  "--expect", "clean_boundary:skin,black")
    d4 = json.loads((tmp / "c4.json").read_text()) if (tmp / "c4.json").is_file() else {"fixtures": []}
    check("CLI add: pixel -> 3D fixture", rc == 0 and len(d4["fixtures"]) == 1 and 0.8 < d4["fixtures"][0]["radius"] < 6,
          str(d4["fixtures"][0]["at"]) if d4["fixtures"] else out[-80:])
    # a phone screenshot: crop, rescale, JPEG, red circle drawn on it
    img = cv2.imread(str(ref))
    x0, y0, sc = 520, 150, 0.62
    crop = cv2.resize(img[y0:y0 + 620, x0:x0 + 700], None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    cxy = (int((truth_px[0] - x0) * sc), int((truth_px[1] - y0) * sc))
    cv2.ellipse(crop, cxy, (34, 28), 20, 0, 350, (40, 40, 200), 5)
    cv2.imwrite(str(tmp / "shot.jpg"), crop, [cv2.IMWRITE_JPEG_QUALITY, 80])
    FX.save({"job": "selftest", "palette": NAMES, "fixtures": []}, tmp / "c5.json")
    rc, out = run(HERE / "circles.py", "from-screenshot", tmp / "shot.jpg", "--model", tmp / "tex.npz", "--palette",
                  ",".join(HEX), "--ref", ref, "--circles", tmp / "c5.json", "--round", 10, "--prefix", "t")
    d5 = json.loads((tmp / "c5.json").read_text())
    ok = rc == 0 and len(d5["fixtures"]) == 1
    err = 99.0
    if ok:
        want = np.array(d4["fixtures"][0]["at"])
        err = float(np.linalg.norm(np.array(d5["fixtures"][0]["at"]) - want))
    check("from-screenshot: circle found, placed within 1 mm", ok and err < 1.0, f"{err:.2f} mm" if ok else out[-200:])
    check("from-screenshot: stubs are todo (fail until written)", ok and d5["fixtures"][0]["expect"]["kind"] == "todo")


# ------------------------------------------------------------------ step 2 ---
def head(n=160):
    """A sphere 'head' with designed, mesh-aligned objects: skin, a black hair cap, two black brows, a white patch
    ('hand') on a lblue band ('shirt').  Returns V, F, labels and the polar / azimuth angle of every face."""
    V, F = sphere(n=n)
    m = 2 * n
    # ring and column of every face, from the way sphere() builds them, so both triangles of a quad get the SAME
    # angles and every boundary below runs along mesh edges (a designed edge, no sawtooth)
    ring = np.r_[np.zeros(m), np.repeat(np.arange(1, n - 1), 2 * m), np.full(m, n - 1)]
    colj = np.r_[np.arange(m), np.tile(np.repeat(np.arange(m), 2), n - 2), np.arange(m)]
    th = (ring + 0.5) * 180.0 / n                                                        # 0 = top
    az = (colj + 0.5) * 2 * np.pi / m
    ph = np.degrees(np.arctan2(np.cos(az), -np.sin(az)))                                 # 0 = front, + = +x
    L = np.zeros(len(F), np.int16)
    L[th < 40] = 1                                                                       # hair cap
    L[(th > 62) & (th < 68) & (ph > 8) & (ph < 30)] = 1                                  # brow (+x)
    L[(th > 62) & (th < 68) & (ph < -8) & (ph > -30)] = 1                                # brow (-x)
    L[th > 120] = 3                                                                      # shirt
    L[(th > 126) & (th < 140) & (np.abs(ph) < 14)] = 2                                   # hand on the shirt
    return V, F, L, th, ph


def test_objects(tmp):
    print("objects: pieces, area, neighbours and edge raggedness per object")
    V, F, L, th, ph = head()
    good = tmp / "good.npz"
    np.savez(good, v=V, f=F, l=L.astype(np.uint8))
    pal = ",".join(HEX)
    names = tmp / "names.json"
    names.write_text(json.dumps({"palette": NAMES}))
    obj = tmp / "objects.json"
    rc, out = run(HERE / "object_score.py", "init", good, "--palette", pal, "--names", names, "-o", obj)
    d = json.loads(obj.read_text()) if obj.is_file() else {"objects": []}
    check("init drafts one object per designed piece", rc == 0 and len(d["objects"]) == 6, f"{len(d['objects'])} objects")
    brows = sorted([o for o in d["objects"] if o["colour"] == "black" and o["area_mm2"][1] < 100],
                   key=lambda o: o["seeds"][0][0])
    hand = [o for o in d["objects"] if o["colour"] == "white"]
    ok = len(brows) == 2 and len(hand) == 1
    if ok:
        brows[0]["id"], brows[1]["id"], hand[0]["id"] = "brow_l", "brow_r", "hand"
        d["pairs"] = [{"a": "brow_l", "b": "brow_r", "area_ratio": [0.8, 1.25], "height_ratio": [0.8, 1.25]}]
        obj.write_text(json.dumps(d))
    check("draft: brows and hand found with skin / shirt as neighbours",
          ok and brows[0]["must_touch"] == ["skin"] and hand[0]["must_touch"] == ["lblue"])
    rc, out = run(HERE / "object_score.py", "check", good, "--palette", pal, "--objects", obj, "--undeclared")
    check("check PASS on the build the manifest came from", rc == 0, out.strip().splitlines()[-1][:60])
    write_3mf(tmp / "good.3mf", V, F, L)
    rc, out = run(HERE / "object_score.py", "check", tmp / "good.3mf", "--objects", obj, "--undeclared")
    check("check PASS on the exported 3MF", rc == 0)

    def variant(name, Lv, *want, flags=("--undeclared",)):
        p = tmp / (name.replace(" ", "_").replace("|", "_") + ".npz")
        np.savez(p, v=V, f=F, l=Lv.astype(np.uint8))
        rc, out = run(HERE / "object_score.py", "check", p, "--palette", pal, "--objects", obj, *flags)
        hit = all(w in out for w in want)
        check(f"FAIL: {name}", rc == 1 and hit,
              next((ln.strip()[:86] for ln in out.splitlines() if ln.startswith("FAIL")), out[-70:]))

    Lv = L.copy(); Lv[(th > 62) & (th < 68) & (ph > 8) & (ph < 30)] = 0
    variant("missing brow", Lv, "brow_r", "missing")
    Lv = L.copy(); Lv[(th > 39) & (th < 63) & (ph > 16) & (ph < 20)] = 1
    variant("brow fused to a hair lock", Lv, "brow_r", "fused with another piece")
    Lv = L.copy(); Lv[(th > 62) & (th < 68) & (ph > 17) & (ph < 20)] = 0
    variant("brow broken in two", Lv, "brow_r")
    Lv = L.copy(); Lv[(th > 62) & (th < 65) & (ph > 8) & (ph < 30)] = 0
    variant("one brow half as tall (pair check)", Lv, "brow_l ~ brow_r")
    Lv = L.copy(); Lv[(th > 85) & (th < 97) & (ph > 150)] = 2
    variant("a white patch on the back of the head", Lv, "undeclared white")
    Lv = L.copy(); Lv[(th > 126) & (th < 140) & (np.abs(ph) < 14)] = 0
    variant("hand in the wrong colour", Lv, "hand", "missing")
    wav = 126 + 2.2 * np.sin(np.radians(ph) * 20 * 2.2)                                   # a texture-guessed, wavy cuff
    Lv = L.copy(); Lv[(th > 120) & (th < 140) & (np.abs(ph) < 14)] = 3
    Lv[(th > wav) & (th < 140) & (np.abs(ph) < 14)] = 2
    variant("ragged hand|shirt edge", Lv, "hand", "ragged", flags=())
    rc, out = run(HERE / "object_score.py", "add-boundary", obj, "--id", "hand|shirt", "--zone", -8, 8, -25, -5, 2, 12,
                  "--colours", "white,lblue")
    rc1, out1 = run(HERE / "object_score.py", "check", good, "--palette", pal, "--objects", obj)
    np.savez(tmp / "rag.npz", v=V, f=F, l=Lv.astype(np.uint8))
    rc2, out2 = run(HERE / "object_score.py", "check", tmp / "rag.npz", "--palette", pal, "--objects", obj)
    check("boundary entry: clean PASS, ragged FAIL", rc == 0 and rc1 == 0 and rc2 == 1 and "hand|shirt" in out2,
          next((ln.strip()[:70] for ln in out2.splitlines() if "hand|shirt" in ln), out1[-70:]))


def test_face(tmp):
    import yaml
    import meshops
    from pipeline import face as FC
    print("face: primitives per style from measured landmarks")
    V, F, C, eyes = synth_head()
    np.savez(tmp / "fh.npz", v=V, f=F, rgb=C)
    ov = {"heads": [{"box": [-19, 19, 2, 38]}], "eyes": {"person1": eyes.tolist()}, "turn_deg": 0}
    (tmp / "fov.json").write_text(json.dumps(ov))
    rc, out = run(HERE / "intake.py", tmp / "fh.npz", tmp / "fin", "--height", 40, "--overrides", tmp / "fov.json")
    if not (tmp / "fin" / "measure.json").is_file():
        print("  skip  (intake did not run: no GL context?)", out[-80:])
        return
    z = np.load(tmp / "fin" / "mesh.npz")
    np.savez(tmp / "fwork.npz", v=z["v"], f=z["f"], l=np.zeros(len(z["f"]), np.uint8))
    res = {}
    for style in ("pixar", "semi_real"):
        jd = tmp / f"fj-{style}"
        run(HERE / "fig.py", "init", jd, "--product", "bust", "--style", style)
        d = yaml.safe_load((jd / "JOB.yaml").read_text())
        d["people"][0]["objects"]["brows"] = None
        d["people"][0]["objects"]["details"] = [{"name": "bindi", "kind": "dot", "colour": "black", "r_mm": 0.6}]
        (jd / "JOB.yaml").write_text(yaml.safe_dump(d))
        rc1, o1 = run(HERE / "face_primitives.py", jd / "JOB.yaml", tmp / "fin" / "measure.json", "-o", jd / "face.json")
        rc2, o2 = run(HERE / "contacts.py", "apply", jd / "face.json", tmp / "fwork.npz", jd / "out.npz", "--palette",
                      ",".join(HEX), "--stage", "post")
        if rc1 or rc2:
            check(f"{style}: face designed and applied", False, (o1 + o2).strip()[-90:])
            return
        zz = np.load(jd / "out.npz")
        a = meshops.face_normals_areas(zz["v"].astype(float), zz["f"])[1]
        cen = zz["v"][zz["f"]].mean(1)
        L = zz["l"]
        eye = lambda sx, k: float(a[(L == k) & (np.sign(cen[:, 0]) == sx) & (cen[:, 2] > 21) & (cen[:, 2] < 27)].sum())  # noqa: E731
        res[style] = {"iris": (eye(-1, 1), eye(1, 1)), "white": (eye(-1, 2), eye(1, 2)), "sizes": o1,
                      "dot": float(a[(L == 1) & (cen[:, 2] > 28)].sum()), "designed": int(zz["designed"].sum())}
    px, sr = res["pixar"], res["semi_real"]
    check("both styles: the same iris in both eyes", all(abs(r["iris"][0] - r["iris"][1]) < 0.08 * r["iris"][0] and r["iris"][0] > 1
                                                           for r in (px, sr)), f"pixar {px['iris']}, semi {sr['iris']}")
    check("pixar: iris 0.52 x opening touches both lids; semi-real 0.8 x is bigger and clipped",
          sr["iris"][0] > px["iris"][0] and "iris r 1.2" in px["sizes"] and "iris r 1.9" in sr["sizes"],
          px["sizes"].splitlines()[0][:70])
    check("pixar has a catchlight, semi-real has none", "catchlight r" in px["sizes"] and "no catchlight" in sr["sizes"])
    check("white shows beside the iris; flat dot painted; faces marked designed",
          min(px["white"]) > 1.0 and px["dot"] > 0.6 and px["designed"] > 100, f"white {px['white']}, dot {px['dot']:.2f} mm2")


def test_preview(tmp):
    import preview_sheets as PV
    print("preview: fixed sheets from the exported file")
    ids = np.zeros((200, 200), np.int64)
    ids[100:104, 20:180] = 1                                   # a 0.2 mm line at 20 px/mm
    ids[40:70, 60:140] = 2                                     # a 1.5 x 4 mm block
    C = np.array([[222, 164, 133], [14, 14, 16], [255, 255, 255]], np.uint8)
    maps = {"ids": ids, "clay": np.full((200, 200, 3), 237, np.uint8)}
    img, lost = PV.as_printed(maps, C, 20.0, 0.4)
    check("as printed: a 0.2 mm line vanishes, a 1.5 mm block stays", (img[101, 100] > 100).all() and (img[55, 100] > 200).all()
          and 1.0 < lost < 2.5, f"{lost:.2f} mm2 too thin")
    V, F, C0, eyes = synth_head()
    L = np.zeros(len(F), np.uint8)
    L[V[F].mean(1)[:, 2] > 30] = 1
    write_3mf(tmp / "pv.3mf", V, F, L)
    rc, out = run(HERE / "preview_sheets.py", tmp / "pv.3mf", "-o", tmp / "pv")
    if rc and "context" in out.lower():
        print("  skip  sheets (no GL context)")
        return
    check("sheets from an exported 3MF: hero, turnaround, labels", rc == 0 and all((tmp / "pv" / n).is_file() for n in
          ("hero_front.png", "turnaround.png", "labels_front.png")), out.strip()[-70:])


def test_holes(tmp):
    print("holes: a colour seen through a gap in another object")
    V, F = sphere(n=120)
    Vo = ((V - [0, 0, 20.0]) * 1.06 + [0, 0, 20.0]).astype(np.float32)      # a hair shell 1.2 mm outside the head
    c = Vo[F].mean(1)
    gap = (c[:, 1] < 0) & (np.hypot(c[:, 0] - 5.0, c[:, 2] - 28.0) < 0.9)   # a small gap in the shell, front
    keep = ~gap
    Vall = np.concatenate([V, Vo])
    Fall = np.concatenate([F, F[keep] + len(V)])
    L = np.concatenate([np.zeros(len(F), np.uint8), np.ones(int(keep.sum()), np.uint8)])   # head skin, shell black
    np.savez(tmp / "hole.npz", v=Vall, f=Fall, l=L)
    Fno = np.concatenate([F, F + len(V)])
    np.savez(tmp / "nohole.npz", v=Vall, f=Fno, l=np.concatenate([np.zeros(len(F), np.uint8), np.ones(len(F), np.uint8)]))
    pal = ",".join(HEX)
    args = ("--palette", pal, "--names", "skin,black,white,lblue", "--surround", "black")
    rc, out = run(HERE / "object_score.py", "holes", tmp / "hole.npz", *args)
    rc0, out0 = run(HERE / "object_score.py", "holes", tmp / "nohole.npz", *args)
    if "context" in (out + out0).lower() and "Error" in (out + out0):
        print("  skip  (no GL context)")
        return
    check("holes: skin through a gap in the hair is found; a closed shell passes", rc == 1 and "seen through black" in out
          and rc0 == 0, next((ln[:90] for ln in out.splitlines() if "FAIL" in ln), out[-80:]))


# ------------------------------------------------------------------ step 3 ---
def raise_patch(V, n, th0, th1, ph0, ph1, height):
    """Push the vertices of an angular patch outwards: a raised object with steep walls and a concave base crease."""
    m = 2 * n
    V = V.copy()
    ring = np.repeat(np.arange(1, n), m)                       # vertex rings 1..n-1 (vertex 0 = top pole)
    colj = np.tile(np.arange(m), n - 1)
    th = ring * 180.0 / n
    az = colj * 2 * np.pi / m
    ph = np.degrees(np.arctan2(np.cos(az), -np.sin(az)))
    sel = np.flatnonzero((th >= th0) & (th <= th1) & (ph >= ph0) & (ph <= ph1)) + 1
    d = V[sel] - [0, 0, 20.0]
    V[sel] = [0, 0, 20.0] + d * (1 + height / 20.0)
    return V


def test_contact(tmp):
    import meshops
    from pipeline import contact as CT
    print("contact: designed primitives, shell, grow, proud, guarded cut")
    V, F, L0, th, ph = head()
    names = {"palette": NAMES}
    pal = ",".join(HEX)
    idx = {"skin": 0, "black": 1, "white": 2, "lblue": 3}
    front = [0.0, -20.0, 20.0]
    area0 = meshops.face_normals_areas(V.astype(float), F)[1].sum()

    def boundary(Vx, Fx, Lx, a, b, zone):
        ids = CT._zone_ids(Vx, Fx, zone)
        return B.raggedness(B.Topo(Vx, Fx, ids), Lx[ids].astype(np.int64), a, b)

    # 1. an ellipse drawn on plain skin: exact outline, watertight, right area, front shell only
    L = np.zeros(len(F), np.int16)
    c = {"id": "e", "method": "primitive", "zone": [-10, 10, -21, 21, 10, 30], "at": front,
         "shape": {"kind": "ellipse", "ru": 4.0, "rv": 2.5}, "colour": "black"}
    V2, F2, L2, par, rep = CT.primitive_contact(V, F, L, c, idx)
    a2 = meshops.face_normals_areas(V2.astype(float), F2)[1]
    check("primitive: ellipse area = pi*ru*rv", abs(rep["painted_mm2"] - np.pi * 10) < 0.8, f"{rep['painted_mm2']} mm2")
    check("primitive: mesh stays watertight, surface unchanged",
          meshops.open_edge_count(F2.astype(np.int64), len(V2)) == 0 and abs(a2.sum() - area0) < 1e-3 * area0,
          f"{len(F)} -> {len(F2)} faces")
    r = boundary(V2, F2, L2, 0, 1, [-10, 10, -21, -10, 10, 30])
    check("primitive: outline is a designed edge", not r["ragged"] and r["rms_mm"] < 0.01,
          f"wiggle {r['wiggle']} rms {r['rms_mm']}")
    check("primitive: only the front shell is painted (not the back of the head)",
          (V2[F2[L2 == 1]].mean(1)[:, 1] < -10).all())
    check("primitive: parent maps new faces to the input faces", len(par) == len(F2) and par.max() < len(F))

    # 2. a buckle: ragged texture-guessed silver ring -> a frame fitted to it, opening kept
    cen = V[F].mean(1)
    u, v = cen[:, 0], cen[:, 2] - 20.0
    rng = np.random.default_rng(1)
    wob = 0.5 * np.sin(u * 4.1) + 0.5 * np.cos(v * 3.3) + rng.normal(0, 0.25, len(F))
    fr = (cen[:, 1] < -10)
    L = np.full(len(F), 3, np.int16)                             # belt
    L[fr & (np.abs(u) < 4.5 + wob) & (np.abs(v) < 3.5 + wob)] = 2    # rough silver blob (white stands in)
    L[fr & (np.abs(u) < 3.0 + wob * 0.6) & (np.abs(v) < 2.0 + wob * 0.6)] = 1   # rough opening
    zone = [-9, 9, -21, -8, 13, 27]
    before = boundary(V, F, L, 2, 3, zone)
    c = {"id": "buckle", "method": "primitive", "zone": zone, "at": front, "normal": [0, -1, 0],
         "shape": {"kind": "frame", "w": 1, "h": 1, "t": 1, "corner": 0.8}, "fit": {"colour": "white"},
         "colour": "white", "outside": "lblue", "reach_mm": 2.0, "only": ["white", "lblue", "black"]}
    V2, F2, L2, par, rep = CT.primitive_contact(V, F, L, c, idx)
    ft = rep.get("fitted", {})
    check("fit: frame size taken from the rough piece", abs(ft.get("w", 0) - 9.0) < 1.2 and abs(ft.get("h", 0) - 7.0) < 1.2
          and 0.8 < ft.get("t", 0) < 2.4, f"w {ft.get('w')} h {ft.get('h')} t {ft.get('t')}")
    after = boundary(V2, F2, L2, 2, 3, zone)
    check("fit: ragged blob -> designed frame edge", before["ragged"] and not after["ragged"],
          f"wiggle {before['wiggle']} -> {after['wiggle']}")
    inner = np.linalg.norm(V2[F2].mean(1) - np.array(front)[None], axis=1) < 0.8
    check("fit: the opening is not painted frame colour", not (L2[inner] == 2).any())

    # 3. teeth crescent and a brow stroke
    f0 = CT.shape_field({"kind": "crescent", "half_w": 4, "top": 0.3, "bottom": 1.4}, np.array([-4.0, 4.0, 0.0, 0.0]),
                        np.array([0.0, 0.0, 0.3, -1.4]))
    check("crescent: pinned at the mouth corners, edges at top / bottom", np.abs(f0).max() < 1e-9)
    L = np.zeros(len(F), np.int16)
    c = {"id": "brow", "method": "primitive", "zone": [-10, 10, -21, 21, 10, 30], "at": front, "colour": "black",
         "shape": {"kind": "stroke", "points": [[-4, 0], [-1, 1.0], [2, 1.2], [4, 0.6]], "w0": 0.8, "w1": 1.6, "w2": 0.5}}
    V2, F2, L2, par, rep = CT.primitive_contact(V, F, L, c, idx)
    r = boundary(V2, F2, L2, 0, 1, [-10, 10, -21, -10, 10, 30])
    check("stroke: a brow curve with a smooth outline", rep["painted_mm2"] > 6 and r["rms_mm"] < 0.01 and r["wiggle"] < 0.12,
          f"{rep['painted_mm2']} mm2, wiggle {r['wiggle']}")

    # 4. grow: a raised brow, half painted -> the whole relief, stopped by the crease at its base
    Vr = raise_patch(V, 160, 62, 68, -12, 12, 0.6)
    inside = (th > 62) & (th < 68) & (np.abs(ph) < 12)
    L = np.zeros(len(F), np.int16)
    L[inside & (np.abs(ph) < 5)] = 1
    c = {"id": "g", "method": "grow", "zone": [-10, 10, -22, -8, 22, 34], "colour": "black", "dist_mm": 6.0,
         "crease_deg": 12, "over": ["skin"]}
    Lg, rep = CT.grow_contact(Vr, F, L, c, idx)
    near = (th > 60.5) & (th < 69.5) & (np.abs(ph) < 13.5)
    check("grow: covers its own relief", (Lg[inside] == 1).mean() > 0.97, f"{(Lg[inside] == 1).mean() * 100:.0f} %")
    check("grow: stops at the base crease", not (Lg[~near] == 1).any(), f"{rep['changed_mm2']} mm2 added")

    # 4b. grow: an `at` picked from a screenshot circle misses the feature by 1.3 mm -> it snaps; 3 mm -> skipped
    blk = np.flatnonzero(L == 1)
    cb = Vr[F[blk]].mean(1).astype(float)
    radial = cb[0] - [0, 0, 20.0]
    radial /= np.linalg.norm(radial)
    off = cb[0] + 1.3 * radial
    Ls, rep_s = CT.grow_contact(Vr, F, L, {**c, "at": off.tolist()}, idx)
    check("grow: `at` 1.3 mm off the feature snaps to it", "skipped" not in rep_s and rep_s["changed_faces"] == rep["changed_faces"]
          and 1.0 < rep_s["snapped_mm"][0] <= 1.5, f"snapped {rep_s.get('snapped_mm')} mm")
    far = cb[0] + 3.0 * radial
    Lf, rep_f = CT.grow_contact(Vr, F, L, {**c, "at": far.tolist()}, idx)
    check("grow: `at` 3 mm off is skipped and says how far", "nearest is" in rep_f.get("skipped", "") and (Lf == L).all(),
          rep_f.get("skipped", "")[:60])
    Lf2, rep_f2 = CT.grow_contact(Vr, F, L, {**c, "at": far.tolist(), "snap_mm": 3.5}, idx)
    check("grow: snap_mm can be raised per contact", "skipped" not in rep_f2 and rep_f2["changed_faces"] == rep["changed_faces"])

    # 4c. grow + refit: a grown brow copies a hairy outline -> refit gives one designed band
    rng2 = np.random.default_rng(3)
    hairy = (th > 62.6 + 0.6 * np.sin(ph * 7)) & (th < 67.4 - 0.6 * np.cos(ph * 5)) & (np.abs(ph) < 12)
    mid_b = Vr[F[np.flatnonzero((np.abs(th - 65) < 1.0) & (np.abs(ph) < 1.5))]].mean((0, 1))
    Lh = np.zeros(len(F), np.int16)
    Lh[hairy] = 1
    zb = [-10, 10, -22, -8, 22, 34]
    r0 = boundary(Vr, F, Lh, 0, 1, zb)
    cr = {"id": "brow", "method": "refit", "kind": "brow", "zone": zb, "at": mid_b.tolist(), "colour": "black",
          "outside": "skin", "right": [1, 0, 0], "join_mm": 6.0}
    V3, F3, L3, par3, rep3 = CT.refit_contact(Vr, F, Lh, cr, idx, np.arange(len(F)))
    r1 = boundary(V3, F3, L3, 0, 1, zb)
    _ = rng2
    check("refit brow: ragged grown edge -> a designed band", "skipped" not in rep3 and r0["ragged"] and not r1["ragged"]
          and 0.6 < rep3["designed_mm2"] / max(rep3["piece_mm2"], 1e-6) < 1.6,
          f"wiggle {r0['wiggle']} -> {r1['wiggle']}; {rep3.get('piece_mm2')} -> {rep3.get('designed_mm2')} mm2")
    # teeth: bumpy white band -> one crescent pinned at the corners
    cenf = V[F].mean(1)
    uu, vv = cenf[:, 0], cenf[:, 2] - 20.0
    bump = 0.25 * np.sin(uu * 5.0)
    Lt = np.zeros(len(F), np.int16)
    Lt[(cenf[:, 1] < -10) & (np.abs(uu) < 5) & (vv < 0.6 * (1 - (uu / 5) ** 2) + bump) & (vv > -1.5 * (1 - (uu / 5) ** 2) + bump * 0.7)] = 2
    zt = [-8, 8, -21, -8, 16, 23]
    t0 = boundary(V, F, Lt, 0, 2, zt)
    ct = {"id": "teeth", "method": "refit", "kind": "teeth", "zone": zt, "at": [0.0, -20.0, 19.6], "colour": "white",
          "outside": "skin", "right": [1, 0, 0], "normal": [0, -1, 0]}
    V4, F4, L4, par4, rep4 = CT.refit_contact(V, F, Lt, ct, idx, np.arange(len(F)))
    t1 = boundary(V4, F4, L4, 0, 2, zt)
    check("refit teeth: tooth bumps -> one smooth crescent", "skipped" not in rep4 and t0["wiggle"] > 2 * max(t1["wiggle"], 1e-3)
          and not t1["ragged"], f"wiggle {t0['wiggle']} -> {t1['wiggle']}; {rep4.get('piece_mm2')} -> {rep4.get('designed_mm2')} mm2")
    # polygon + clip: an iris clipped by an almond opening
    alm = [[-3, 0], [-1.5, 1.2], [0, 1.5], [1.5, 1.2], [3, 0], [1.5, -1.2], [0, -1.5], [-1.5, -1.2]]
    L0s = np.zeros(len(F), np.int16)
    cw = {"id": "white", "method": "primitive", "zone": [-10, 10, -21, 21, 10, 30], "at": front, "normal": [0, -1, 0],
          "shape": {"kind": "polygon", "points": alm}, "colour": "white"}
    ci = {"id": "iris", "method": "primitive", "zone": [-10, 10, -21, 21, 10, 30], "at": front, "normal": [0, -1, 0],
          "shape": {"kind": "ellipse", "ru": 2.0, "rv": 2.0, "clip": {"kind": "polygon", "points": alm}}, "colour": "black"}

    class M_:                                                   # the two stages through apply(), as the CLI does
        pass
    m_ = M_(); m_.V, m_.F, m_.L, m_.parent, m_.hexes = V, F, L0s, None, HEX
    V5, F5, L5, par5, reps5 = CT.apply(m_, {"palette": NAMES, "contacts": [cw, ci]}, stage="post")
    des5 = CT.apply.last_designed
    a5 = meshops.face_normals_areas(V5.astype(float), F5)[1]
    cz = V5[F5].mean(1)
    iris_a = a5[(L5 == 1)].sum()
    check("polygon + clip: the iris is cut by the lids, white only at the sides", 9.0 < iris_a < 11.5
          and (np.abs(cz[L5 == 1][:, 2] - 20.0) < 1.55).all() and a5[L5 == 2].sum() > 1.0, f"iris {iris_a:.2f} mm2 (full circle 12.57)")
    check("stage filter: pre runs no primitive", len(CT.apply(m_, {"palette": NAMES, "contacts": [cw, ci]}, stage="pre")[4]) == 0)
    # speck merge after the designs: an undesigned speck goes, the designed pieces stay
    L6 = L5.copy()
    spk = np.flatnonzero((np.linalg.norm(cz - np.array([8.0, -18.0, 22.0])[None], axis=1) < 0.5))
    L6[spk] = 3
    L7, nmer, amm = CT.merge_specks(V5, F5, L6.astype(np.int64), des5, 1.5, [-12, 12, -22, -8, 10, 30])
    check("specks: an undesigned speck is merged, the designed iris and white stay", nmer >= 1 and not (L7[spk] == 3).any()
          and (L7[L5 == 1] == 1).all() and (L7[L5 == 2] == 2).all(), f"{nmer} merged, {amm} mm2")

    # 5. proud: a thumb standing on a garment, both in the garment colour
    Vt = raise_patch(V, 160, 86, 94, -6, 6, 0.9)
    thumb = (th > 86.5) & (th < 93.5) & (np.abs(ph) < 5.5)
    L = np.full(len(F), 3, np.int16)
    at = [0.0, -20.9, 20.0]
    c = {"id": "t", "method": "proud", "zone": [-12, 12, -23, -8, 8, 32], "colour": "skin", "at": at, "normal": [0, -1, 0],
         "radius": 3.5, "base_ring": [4.5, 8.0], "base": ["lblue"], "min_height": 0.4, "from": ["lblue"]}
    Lp, rep = CT.proud_contact(Vt, F, L, c, idx)
    outside = ~((th > 85) & (th < 95) & (np.abs(ph) < 7))
    check("proud: the thumb takes skin, the garment does not", (Lp[thumb] == 0).mean() > 0.95 and not (Lp[outside] == 0).any(),
          f"{rep['changed_mm2']} mm2, base fit rms {rep['base_fit_rms_mm']}")

    # 6. cut: one clear crease -> the boundary lands on it; a creaseless noisy zone -> it reverts itself
    Vc = raise_patch(V, 160, 0, 100, -180, 180, 1.0)                   # everything above th = 100 stands 1 mm proud
    wav = 100 + 3.0 * np.sin(np.radians(ph) * 9)
    L = np.where(th < wav, 0, 3).astype(np.int16)
    zone = [-12, 12, -23, -8, 8, 24]
    c = {"id": "c", "method": "cut", "zone": zone, "a": "skin", "b": "lblue", "band_mm": 2.5}
    Lc, rep = CT.cut_contact(Vc, F, L, c, idx)
    ids = CT._zone_ids(Vc, F, zone)
    edge_th = th[ids][(Lc[ids] == 0)].max()
    check("cut: one clear crease -> a clean edge on the crease", "reverted" not in rep and not rep["after"]["ragged"]
          and abs(edge_th - 100) < 1.5, f"wiggle {rep['before']['wiggle']} -> {rep['after']['wiggle']}, edge at {edge_th:.1f} deg")
    np.savez(tmp / "c_in.npz", v=Vc, f=F, l=L.astype(np.uint8))
    (tmp / "contacts.json").write_text(json.dumps({"palette": NAMES, "contacts": [c]}))
    rc, out = run(HERE / "contacts.py", "apply", tmp / "contacts.json", tmp / "c_in.npz", tmp / "c_out.npz", "--palette", pal)
    z = np.load(tmp / "c_out.npz") if (tmp / "c_out.npz").is_file() else {}
    check("CLI apply writes v, f, l, parent", rc == 0 and all(k in z for k in ("v", "f", "l", "parent")), out.strip()[-60:])
    # the job palette is a bare hex list: names come from --names (label order), palette.json "names", or JOB.yaml
    (tmp / "nopal.json").write_text(json.dumps({"contacts": [c]}))
    rc, out = run(HERE / "contacts.py", "apply", tmp / "nopal.json", tmp / "c_in.npz", tmp / "n0.npz", "--palette", pal)
    check("no palette block and no --names: refused with the fix named", rc != 0 and "--names" in out and "lblue" in out)
    rc, out = run(HERE / "contacts.py", "apply", tmp / "nopal.json", tmp / "c_in.npz", tmp / "n1.npz", "--palette", pal,
                  "--names", "skin,black,white,lblue")
    same = (tmp / "n1.npz").is_file() and (np.load(tmp / "n1.npz")["l"] == np.load(tmp / "c_out.npz")["l"]).all()
    check("--names in label order of the bare hex list", rc == 0 and same, out.strip()[-50:])
    (tmp / "palette.json").write_text(json.dumps({"palette": HEX, "names": ["skin", "black", "-", "lblue"]}))
    rc, out = run(HERE / "contacts.py", "apply", tmp / "nopal.json", tmp / "c_in.npz", tmp / "n2.npz", "--palette",
                  tmp / "palette.json")
    check("palette.json carrying its own names list", rc == 0 and (tmp / "n2.npz").is_file(), out.strip()[-50:])
    nm = MD.read_names("skin,black,white", pal)
    check("read_names: list form, a=#hex form, too many names refused", nm == {"skin": ["#DEA485"], "black": ["#141414"],
          "white": ["#F4F4F2"]} and MD.read_names("a=#112233,a=#445566") == {"a": ["#112233", "#445566"]}
          and _raises(lambda: MD.read_names("a,b,c,d,e", pal)))
    ok_fx = fixture("f", [0.0, -20.0, 20.0], 1.5, {"kind": "colour", "colour": "skin"})
    (tmp / "circ_nopal.json").write_text(json.dumps({"fixtures": [ok_fx]}))
    np.savez(tmp / "plain.npz", v=V, f=F, l=np.zeros(len(F), np.uint8))
    rc, out = run(HERE / "circles.py", "check", tmp / "plain.npz", "--palette", pal, "--circles", tmp / "circ_nopal.json",
                  "--names", "skin,black,white,lblue")
    rc0, out0 = run(HERE / "circles.py", "check", tmp / "plain.npz", "--palette", pal, "--circles", tmp / "circ_nopal.json")
    check("circles.py check takes --names too (and refuses without)", rc == 0 and rc0 != 0, out.strip().splitlines()[-1][:60])
    (tmp / "bad.json").write_text(json.dumps({"palette": NAMES, "contacts": [{"id": "x", "zone": zone}]}))
    rc, out = run(HERE / "contacts.py", "apply", tmp / "bad.json", tmp / "c_in.npz", tmp / "x.npz", "--palette", pal)
    check("a contact without a method is refused (no default)", rc != 0 and "no default" in out)
    _ = names


# ------------------------------------------------------------------ step 4 ---
def test_job(tmp):
    import yaml
    from pipeline import job as JB
    from pipeline import rules as R
    print("job: JOB.yaml spec, rules as numbers, plan before colouring")
    jd = tmp / "job-x"
    rc, out = run(HERE / "fig.py", "init", jd, "--product", "figure", "--style", "pixar")
    rc2, out2 = run(HERE / "fig.py", "validate", jd / "JOB.yaml")
    check("init writes a JOB.yaml that validates", rc == 0 and rc2 == 0, out2.splitlines()[-1])
    d = yaml.safe_load((jd / "JOB.yaml").read_text())

    def errs(mut):
        import copy
        e = copy.deepcopy(d)
        mut(e)
        return " | ".join(JB.validate(e)[0])

    check("unknown style -> ask the owner", "ask the owner" in errs(lambda e: e.update(style="funko")))
    check("a spool that is not on the shelf is an error", "not on the shelf" in errs(lambda e: e["palette"].update(maroon="Maroon")))
    check("a colour outside the palette is an error", "not in the palette" in errs(lambda e: e["people"][0]["objects"].update(hair="gold")))
    check("brown irises are an error", "irises are black" in errs(lambda e: e["people"][0]["objects"]["eyes"].update(iris="brown")))
    check("lipstick is an error", "lipstick" in errs(lambda e: e["people"][0]["objects"]["mouth"].update(lipstick=True)))
    check("two-tone hair is an error", "two-tone" in errs(lambda e: e["people"][0]["objects"].update(hair=["black", "white"])))
    e5 = dict(d)
    e5["palette"] = {"skin": "Apricot", "black": "Black", "white": "Pure White", "red": "Red", "pink": "Pink"}
    e5["people"] = [{"id": "girl", "objects": {"skin": "skin", "hair": "black", "eyes": {"style": "pixar"},
                                                "band": {"colour": "pink"}, "garments": [{"name": "top", "colour": "red"},
                                                                                         {"name": "socks", "colour": "white"}]}}]
    w = " | ".join(JB.validate(e5)[1])
    check("five colours on one person is flagged before colouring", "5 colours on 4 heads" in w)
    px, wp = R.eye_design("pixar", 4.0)
    check("Pixar eye from a 4.0 mm opening: iris 2.08, catchlight 0.62, lash 0.45",
          abs(px["iris_radius_mm"] - 2.08) < 1e-6 and abs(px["catchlight_radius_mm"] - 0.624) < 1e-6 and px["lash_mm"] == 0.45 and not wp)
    sr, ws = R.eye_design("semi_real", 0.61)
    check("semi-real 0.61 mm opening: face-too-small and thin-lash warnings", abs(sr["iris_radius_mm"] - 0.488) < 1e-6
          and any("too small" in x for x in ws) and any("lash" in x for x in ws) and sr["catchlight_radius_mm"] is None)
    d2 = dict(d)
    d2["style"] = "semi_real"
    d2["measured"] = {"eyes": {"person1": {"left_opening_mm": 0.85, "right_opening_mm": 0.77}}}
    der, wd = JB.derive(d2)
    check("semi-real: both eyes use the smaller opening and one radius", der["eyes"]["person1"]["left_opening_mm"] == 0.77
          and abs(der["eyes"]["person1"]["iris_radius_mm"] - 0.616) < 1e-6)
    check("palette names carry slicer and preview hex for skin", set(JB.palette_hexes(d)["skin"]) == {"#E6BAA8", "#DEA485"})

    # plan: five colours stacked in height (a plan exists) vs side by side (no plan in any orientation)
    V, F = sphere(n=64)
    c = V[F].mean(1)
    hx5 = HEX + ["#C8202C"]
    stacked = np.clip((c[:, 2] / 40.0 * 5).astype(int), 0, 4)
    az = np.degrees(np.arctan2(c[:, 1], c[:, 0])) % 360
    side = np.clip((az / 72).astype(int), 0, 4)
    write_3mf(tmp / "stacked.3mf", V, F, stacked, hx5)
    write_3mf(tmp / "side.3mf", V, F, side, hx5)
    job = jd / "JOB.yaml"
    rc, out = run(HERE / "fig.py", "plan", job, tmp / "stacked.3mf", "-o", tmp / "PLAN_a.md")
    check("plan: 5 colours stacked in height -> a 4-head plan exists", rc == 0 and "plan exists" in out, out.splitlines()[-2][:70] if out else "")
    rc, out = run(HERE / "fig.py", "plan", job, tmp / "side.3mf", "-o", tmp / "PLAN_b.md")
    check("plan: 5 colours side by side -> split or merge, exit 1", rc == 1 and "SPLIT or MERGE" in out)
    rc, out = run(HERE / "fig.py", "gate", job, tmp / "stacked.3mf")
    check("gate: missing circles / objects / read-back are failures, not skips", rc == 1 and "not found" in out and "GATE FAIL" in out)


# ------------------------------------------------------------------ intake / measure ---
def synth_head(yaw_deg=0.0, n=240):
    """A 40 mm head: two sunk almond eye openings (6 x 3 mm, 12 mm apart, dark iris in the texture) and a level
    mouth groove 10 mm wide, all on the front; optionally turned about Z."""
    V, F = sphere(n=n)
    V = V.astype(np.float64)
    d = V - [0, 0, 20.0]
    u, v = V[:, 0], V[:, 2] - 20.0
    frontv = V[:, 1] < -8
    C = np.tile(np.array([222, 164, 133], np.uint8), (len(V), 1))
    for ex in (-6.0, 6.0):
        e = ((u - ex) / 3.0) ** 2 + ((v - 4.0) / 1.5) ** 2
        sel = frontv & (e < 1.0)
        V[sel] = [0, 0, 20.0] + d[sel] * (1 - 0.7 / 20.0)
        C[frontv & (np.hypot(u - ex, v - 4.0) < 1.0)] = 20
    groove = frontv & (np.abs(u) < 5.0) & (np.abs(v + 8.0) < 0.45)
    V[groove] = [0, 0, 20.0] + d[groove] * (1 - 0.5 / 20.0)
    eyes = np.array([[-6.0, -np.sqrt(400 - 36 - 16) * (1 - 0.7 / 20.0), 24.0], [6.0, -np.sqrt(400 - 36 - 16) * (1 - 0.7 / 20.0), 24.0]])
    if yaw_deg:
        a = np.radians(yaw_deg)
        R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        V, eyes = V @ R.T, eyes @ R.T
    return V.astype(np.float32), F, C, eyes


def test_intake(tmp):
    from pipeline import intake as IN
    print("intake: weld, topology, soles, face frame, openings traced on the sculpt")
    V, F, C, eyes = synth_head()
    Vs = V[F].reshape(-1, 3)                                   # triangle soup, as a GLB split along seams
    Fs = np.arange(len(Vs), dtype=np.int32).reshape(-1, 3)
    Vw, Fw, Cw, degen = IN.weld(Vs, Fs, C[F].reshape(-1, 3))
    topo, _ = IN.topology(Vw, Fw)
    check("weld: a triangle soup becomes one closed body", len(Vw) == len(V) and topo["open_edges"] == 0
          and topo["nonmanifold_edges"] == 0 and topo["bodies"] == 1, f"{len(Vs)} -> {len(Vw)} vertices")
    so = IN.soles(V, F)
    keep = None                                                # the same head with its bottom 5 mm cut flat
    Vc = V.copy()
    Vc[:, 2] = np.maximum(Vc[:, 2], 5.0) - 5.0
    sc = IN.soles(Vc, F)
    check("soles: a round bottom is flagged, a plane-cut one passes", not so["flat_enough"] and so["cut_mm_for_80pct"] is not None
          and sc["flat_enough"], f"{so['contact_share']} -> {sc['contact_share']}; cut {so['cut_mm_for_80pct']} mm")
    _ = keep
    try:
        IN.Ortho(V, F, C)
    except Exception as e:                                     # no GL context on this machine
        print(f"  skip  face-frame cases (no GL context: {type(e).__name__})")
        return
    res = {}
    for yaw in (0.0, 25.0):
        Vy, Fy, Cy, ey = synth_head(yaw)
        np.savez(tmp / f"head{int(yaw)}.npz", v=Vy, f=Fy, rgb=Cy)
        lo, hi = Vy.min(0), Vy.max(0)
        off = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
        ov = {"heads": [{"box": [-19, 19, 2, 38]}], "eyes": {"person1": (ey - off).tolist()}, "turn_deg": 0}
        (tmp / "ov.json").write_text(json.dumps(ov))
        rc, out = run(HERE / "intake.py", tmp / f"head{int(yaw)}.npz", tmp / f"in{int(yaw)}", "--height", 40,
                      "--overrides", tmp / "ov.json", "--no-mesh")
        res[yaw] = json.loads((tmp / f"in{int(yaw)}" / "measure.json").read_text())["heads"]["person1"]
    h0, h25 = res[0.0], res[25.0]
    check("face frame: frontal head yaw 0, turned head yaw 25", abs(h0["yaw_deg"]) < 1.5 and abs(abs(h25["yaw_deg"]) - 25) < 2.5
          and abs(h0["interocular_mm"] - 12) < 0.3 and abs(h25["interocular_mm"] - 12) < 0.3,
          f"yaw {h0['yaw_deg']} / {h25['yaw_deg']}, eyes {h0['interocular_mm']} mm apart")
    ok = all(abs(h0[k]["width_mm"] - 6.0) < 0.6 and abs(h0[k]["opening_mm"] - 3.0) < 0.5 for k in ("eye_l", "eye_r"))
    check("openings traced on the sculpt: 6 x 3 mm", ok, f"L {h0['eye_l']['width_mm']} x {h0['eye_l']['opening_mm']}  "
          f"R {h0['eye_r']['width_mm']} x {h0['eye_r']['opening_mm']}")
    same = all(abs(h25[k]["width_mm"] - h0[k]["width_mm"]) < 0.35 and abs(h25[k]["opening_mm"] - h0[k]["opening_mm"]) < 0.3
               for k in ("eye_l", "eye_r"))
    check("a head turned 25 deg measures the same in its FACE frame", same,
          f"L {h25['eye_l']['width_mm']} x {h25['eye_l']['opening_mm']}  R {h25['eye_r']['width_mm']} x {h25['eye_r']['opening_mm']}")
    mo = h0["mouth"]
    check("mouth line: 10 mm level crease found, no teeth", abs(mo.get("width_mm", 0) - 10) < 1.0 and not mo.get("teeth_seen"),
          f"{mo.get('width_mm')} mm")
    check("sheets written for the eye to check", (tmp / "in0" / "measure_person1.png").is_file()
          and (tmp / "in0" / "sides-texture.png").is_file())


def test_review(tmp):
    print("review: the camera of a close-up must SEE the spot (2026-12-22: 28 of 246 test spots were hidden)")
    sys.path.insert(0, str(HERE / "qa"))
    try:
        import embreex  # noqa: F401
        import review_crops as RC
    except ImportError as e:
        print(f"  skip  review cases ({e})")
        return

    def sheet(x0, x1, z0, z1, y, step=.25):                    # a flat grid that faces the front (-Y)
        X, Z = np.meshgrid(np.arange(x0, x1 + 1e-6, step), np.arange(z0, z1 + 1e-6, step), indexing="ij"); n, m = X.shape
        i = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).ravel()
        return np.c_[X.ravel(), np.full(X.size, float(y)), Z.ravel()], np.vstack([np.c_[i, i + m, i + 1], np.c_[i + 1, i + m, i + m + 1]])
    a, fa = sheet(-10, 10, 0, 20, 0)                           # a wall
    b, fb = sheet(-4, 4, 4, 16, -5)                            # a plate 5 mm in front of its middle
    try:
        C = RC.Crops(np.vstack([a, b]), np.vstack([fa, fb + len(a)]), np.zeros(len(fa) + len(fb), int), ["#DEA485"])
    except Exception as e:  # noqa: BLE001
        print(f"  skip  review cases (no GL context: {type(e).__name__})")
        return
    y, e = C.view([0, 0, 10])
    check("a spot behind a plate: straight on sees nothing", C.seen([0, 0, 10], 0, 0) == 0)
    check("a spot behind a plate: the camera moves to where it is seen", C.seen([0, 0, 10], y, e) > .2, f"yaw {y:.0f} elev {e:.0f}")
    y, e = C.view([8, 0, 2])
    check("a free spot keeps the straight view", abs(y) < 1 and abs(e) < 1, f"yaw {y:.0f} elev {e:.0f}")


GROUPS = {"circles": test_circles, "objects": test_objects, "contact": test_contact, "job": test_job,
          "intake": test_intake, "holes": test_holes, "face": test_face,
          "preview": test_preview, "review": test_review}


def main():
    want = sys.argv[1:] or list(GROUPS)
    with tempfile.TemporaryDirectory() as t:
        for g in want:
            GROUPS[g](Path(t))
    n, ok = len(RESULTS), sum(RESULTS)
    print(f"\n{ok}/{n} passed")
    return 0 if ok == n else 1


if __name__ == "__main__":
    raise SystemExit(main())
