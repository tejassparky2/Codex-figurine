#!/usr/bin/env python3
"""Offline self-test.  No API keys, no network, no credits.

    python3 scripts/selftest.py

Exercises everything that does not talk to fal or Tripo:

  * 3MF write -> read round trip, colorgroup and Bambu paint_color
  * GLB write -> read round trip with texture sampling
  * the full Stage 4 colour path on a synthetic fixture
  * that --black-chroma actually reduces the black share
  * that --open actually removes thin bands and keeps thick ones
  * the part-space -> mm global affine and the paint transfer, against a
    synthetic "segmentation" built in a unit box with a rotated up axis
  * the bare-3MF hard stop that kept two blank parts from shipping

Run it after any change to the geometry or colour code.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import align  # noqa: E402
import glbread  # noqa: E402
import glbwrite  # noqa: E402
import make_test_fixture  # noqa: E402
import mesh3mf  # noqa: E402
import meshutil  # noqa: E402
import split_painted_3mf as splitmod  # noqa: E402

ROOT = HERE.parent
PASS, FAIL = [], []


def check(name: str, cond: bool, detail: str = ""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'ok  ' if cond else 'FAIL'}  {name}" + (f"   {detail}" if detail else ""))


def run(args, cwd=ROOT):
    r = subprocess.run([sys.executable, *args], cwd=cwd,
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def pct_of(out: str, hexcode: str) -> float:
    for line in out.splitlines():
        if hexcode in line and "%" in line:
            try:
                return float(line.split(hexcode)[1].split("%")[0].strip())
            except Exception:  # noqa: BLE001
                continue
    return -1.0


def main():
    tmp = Path(tempfile.mkdtemp(prefix="figurines-selftest-"))
    print(f"selftest workspace: {tmp}\n")

    # ---------------------------------------------------------------- fixture
    print("fixture")
    glb, geo = make_test_fixture.build(tmp)
    check("fixture files exist", glb.exists() and geo.exists())

    V, F, C = glbread.load_colored(glb)
    check("GLB round trip", len(V) > 1000 and len(F) > 1000 and C.shape[1] == 3,
          f"{len(V):,} verts, {len(F):,} faces")
    check("GLB texture sampled", C.std() > 10, f"colour std {C.std():.1f}")

    tm = mesh3mf.read_3mf(geo)
    check("3MF round trip", len(tm.mesh.vertices) == len(V),
          f"{len(tm.mesh.vertices):,} verts")
    check("3MF has build items", len(tm.build_items) == 1)

    # ------------------------------------------------------------ colour path
    print("\nstage 4: colour")
    pal = "#1B3C9E,#B81E1E,#D9A128,#E8B98F,#14100E"
    base = ["scripts/colorize_3mf.py", str(glb), "--geometry", str(geo),
            "--palette", pal, "--height", "120", "--obj"]

    rc, out_plain = run(base + ["-o", str(tmp / "plain.3mf")])
    check("colorize runs", rc == 0)
    err = [l for l in out_plain.splitlines() if "colour transfer" in l]
    mean = float(err[0].split("mean")[1].split("mm")[0]) if err else 9.9
    check("colour transfer is lossless", mean < 0.01, f"mean {mean:.4f} mm")

    black_plain = pct_of(out_plain, "#14100E")
    check("fixture reproduces the shadow-to-black defect", black_plain > 25,
          f"black {black_plain:.1f}%")

    rc, out_bc = run(base + ["-o", str(tmp / "bc.3mf"), "--black-chroma", "8"])
    black_bc = pct_of(out_bc, "#14100E")
    check("--black-chroma reduces black", rc == 0 and black_bc < black_plain * 0.6,
          f"{black_plain:.1f}% -> {black_bc:.1f}%")

    rc, out_open = run(base + ["-o", str(tmp / "open.3mf"), "--black-chroma", "8",
                               "--open", "#E8B98F=6"])
    line = [l for l in out_open.splitlines() if "--open" in l and "components" in l]
    ok_open = False
    if line:
        seg = line[0].split("components")[1]
        before, after = seg.split("->")[0], seg.split("->")[1].split(",")[0]
        ok_open = int(after) < int(before)
    check("--open removes thin bands", rc == 0 and ok_open,
          line[0].strip() if line else "no report")

    # --------------------------------------------------------------- stage 5
    print("\nstage 5: verify and render")
    rc, out_v = run(["scripts/verify_3mf.py", str(tmp / "bc.3mf")])
    check("verify passes a good file", rc == 0 and "1/1 passed" in out_v)
    check("verify sees the build item", "<build>: 1 item(s)" in out_v)

    rc, _ = run(["scripts/render_3mf.py", str(tmp / "bc.3mf"),
                 "-o", str(tmp / "views.png"), "--angles", "0,90",
                 "--width", "220", "--height", "300"])
    check("render produces a sheet", rc == 0 and (tmp / "views.png").exists())

    # a file with no build items must FAIL verification
    import zipfile
    broken = tmp / "broken.3mf"
    with zipfile.ZipFile(tmp / "bc.3mf") as z:
        items = [(n, z.read(n)) for n in z.namelist()]
    with zipfile.ZipFile(broken, "w", zipfile.ZIP_DEFLATED) as z:
        for n, d in items:
            if n.endswith("3dmodel.model"):
                d = d.replace(b'<build><item objectid="2" '
                              b'transform="1 0 0 0 1 0 0 0 1 0 0 0"/></build>',
                              b"<build/>")
            z.writestr(n, d)
    rc, out_b = run(["scripts/verify_3mf.py", str(broken)])
    check("verify REJECTS a file with no build items",
          rc != 0 and "BLANK PLATE" in out_b)

    # --------------------------------------------------------------- bridge
    print("\nbridge: colorgroup -> Bambu project")
    painted = tmp / "bc_painted.3mf"
    rc, out_p = run(["scripts/colorgroup_to_painted.py", str(tmp / "bc.3mf"),
                     "-o", str(painted)])
    check("conversion runs", rc == 0 and painted.exists())
    pm = mesh3mf.read_3mf(painted)
    check("mesh and build are in separate files",
          pm.obj_entry != pm.build_entry,
          f"{pm.obj_entry} vs {pm.build_entry}")
    check("paint codes survive", pm.mesh.paint_codes is not None)
    check("filament palette written", len(pm.filament_colour) == 5)
    src_mesh = mesh3mf.read_3mf(tmp / "bc.3mf").mesh
    check("mesh copied verbatim",
          len(pm.mesh.vertices) == len(src_mesh.vertices)
          and len(pm.mesh.triangles) == len(src_mesh.triangles))

    # --------------------------------------------------------------- stage 6
    print("\nstage 6: split")
    rc, out_s = run(["scripts/split_painted_3mf.py", str(tmp / "bc.3mf"),
                     "-o", str(tmp / "split")])
    check("splitter HARD-STOPS on a bare 3MF",
          rc != 0 and "BARE 3MF" in out_s)
    check("and names the fix", "colorgroup_to_painted.py" in out_s)

    # synthetic segmentation: unit box, rotated up axis, split by height
    gm = pm.mesh
    cent = meshutil.face_centroids(gm.vertices, gm.triangles)
    lo, hi = gm.vertices[:, 2].min(), gm.vertices[:, 2].max()
    cut = lo + 0.72 * (hi - lo)
    groups = [cent[:, 2] >= cut, cent[:, 2] < cut]

    ext = (gm.vertices.max(axis=0) - gm.vertices.min(axis=0)).max()
    ctr = (gm.vertices.max(axis=0) + gm.vertices.min(axis=0)) / 2.0
    R = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]])   # Z-up -> Y-up

    part_v, part_f = [], []
    for sel in groups:
        f = gm.triangles[sel]
        used = np.unique(f)
        remap = np.full(len(gm.vertices), -1, dtype=np.int64)
        remap[used] = np.arange(len(used))
        v = ((gm.vertices[used] - ctr) / ext) @ R.T
        part_v.append(v)
        part_f.append(remap[f])

    seg_glb = tmp / "fake_segmented.glb"
    _write_multipart_glb(seg_glb, part_v, part_f)
    parts = glbread.load_parts(seg_glb)
    check("multi-part GLB round trip", len(parts) == 2,
          f"{len(parts)} parts")

    all_pv = np.vstack([p[1] for p in parts])
    xform, stats = align.make_transform(gm.vertices, all_pv, verbose=False)
    check("global affine finds the right orientation",
          stats["mean_mm"] < 0.01,
          f"mean {stats['mean_mm']:.4f} mm, scale {stats['scale']:.3f}, "
          f"orientation {stats['orientation']}")

    from scipy.spatial import cKDTree
    tree = cKDTree(cent)
    codes = np.array([c or "" for c in gm.paint_codes], dtype=object)
    transferred, verbatim = [], 0
    for _nm, pv, pf in parts:
        pc = meshutil.face_centroids(xform(pv), pf)
        d, idx = tree.query(pc, k=1, workers=-1)
        transferred.append(codes[idx])
        verbatim += int((d < 1e-3).sum())
    total = sum(len(t) for t in transferred)
    check("paint transfers verbatim", verbatim / total > 0.98,
          f"{100.0*verbatim/total:.2f}% at 0.000 mm")

    head = transferred[0]
    uniq_head = sorted(set(head.tolist()))
    stray = [c for c in uniq_head if (head == c).mean() < 0.02]
    swept, n = splitmod.sweep_codes(xform(parts[0][1]), parts[0][2], head,
                                   set(stray)) if stray else (head, 0)
    check("sweep removes stray codes",
          (not stray) or set(swept.tolist()).isdisjoint(set(stray)),
          f"{n:,} faces swept out of {stray}" if stray
          else "no strays in this fixture")

    # ------------------------------------------------------------------ done
    print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
    if FAIL:
        for f in FAIL:
            print(f"  FAILED: {f}")
        return 1
    print(f"\nworkspace kept at {tmp}")
    return 0


def _write_multipart_glb(path, part_v, part_f):
    """A GLB whose scene holds each part as its own node -- the shape Tripo's
    mesh/segment returns."""
    import json
    import struct

    def pad4(b):
        return b + b"\x00" * ((4 - len(b) % 4) % 4)

    blobs, accessors, views, meshes, nodes = [], [], [], [], []
    cur = 0
    for i, (v, f) in enumerate(zip(part_v, part_f)):
        V = np.asarray(v, np.float32)
        F = np.asarray(f, np.uint32).ravel()
        for blob in (V.tobytes(), F.tobytes()):
            views.append({"buffer": 0, "byteOffset": cur, "byteLength": len(blob)})
            blobs.append(blob)
            cur += len(pad4(blob))
        accessors.append({"bufferView": 2 * i, "componentType": 5126,
                          "count": int(len(V)), "type": "VEC3",
                          "min": V.min(0).tolist(), "max": V.max(0).tolist()})
        accessors.append({"bufferView": 2 * i + 1, "componentType": 5125,
                          "count": int(F.size), "type": "SCALAR"})
        meshes.append({"name": f"part_{i}", "primitives": [
            {"attributes": {"POSITION": 2 * i}, "indices": 2 * i + 1, "mode": 4}]})
        nodes.append({"mesh": i, "name": f"part_{i}"})

    binary = b"".join(pad4(b) for b in blobs)
    gltf = {"asset": {"version": "2.0"}, "scene": 0,
            "scenes": [{"nodes": list(range(len(nodes)))}],
            "nodes": nodes, "meshes": meshes, "accessors": accessors,
            "bufferViews": views, "buffers": [{"byteLength": len(binary)}]}
    js = json.dumps(gltf).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<4sII", b"glTF", 2,
                             12 + 8 + len(js) + 8 + len(binary)))
        fh.write(struct.pack("<II", len(js), 0x4E4F534A))
        fh.write(js)
        fh.write(struct.pack("<II", len(binary), 0x004E4942))
        fh.write(binary)


if __name__ == "__main__":
    sys.exit(main())
