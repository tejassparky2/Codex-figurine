#!/usr/bin/env python3
"""Offline tests for the Workflow V2 tools in pipeline/ (no keys, no network, no customer data).

    python scripts/selftest_pipeline.py            # all steps
    python scripts/selftest_pipeline.py circles    # one group: circles | objects | contact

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


GROUPS = {"circles": test_circles, "objects": test_objects}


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
