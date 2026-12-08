#!/usr/bin/env python3
"""selftest: builds small objects through every Python route and checks the results. No network, no slicer, no
Blender, no OpenSCAD needed. Run it after installing, and after changing anything:

    python tests/selftest.py

Every check prints PASS or FAIL; the exit code is the number of failures."""
import json
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
S = HERE.parent / "scripts"
sys.path.insert(0, str(S))
from export_glb import load_3mf  # noqa: E402
from parts_to_3mf import open_edges, read_stl, volume  # noqa: E402

fails = 0


def check(name, ok, detail=""):
    global fails
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))
    fails += not ok


def run(*args):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-2000:], r.stderr[-2000:])
    return r


def mesh_volume(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6)


def glb_info(path):
    b = Path(path).read_bytes()
    magic, ver, length = struct.unpack("<III", b[:12])
    jl, jt = struct.unpack("<II", b[12:20])
    js = json.loads(b[20:20 + jl])
    return magic == 0x46546C67 and ver == 2 and length == len(b) and jt == 0x4E4F534A, js


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
    td = Path(td)

    # 1. image -> 3MF: a black badge, white disc, red square, keyring hole, on a white background
    im = Image.new("RGB", (600, 300), "white"); d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, 580, 280), 60, fill="#111111")
    d.ellipse((200, 70, 360, 230), fill="#F5F5F5"); d.rectangle((420, 100, 520, 200), fill="#D62828")
    d.ellipse((50, 125, 100, 175), fill="white")                       # the keyring hole
    im.save(td / "badge.png")
    r = run(S / "image_to_3mf.py", td / "badge.png", "-o", td / "badge.3mf", "--width", 60,
            "--palette", "#111111,#F5F5F5,#D62828", "--glb", td / "badge.glb", "--stl-dir", td / "stl")
    check("image_to_3mf runs", r.returncode == 0)
    V, F, Sl, cols = load_3mf(td / "badge.3mf")
    ext = V.max(0) - V.min(0)
    check("3MF size = --width", abs(ext[0] - 56) < 0.5, f"{ext[0]:.2f} mm wide (art is 56 of 60 mm)")
    check("3MF closed (0 open edges)", open_edges(F) == 0)
    check("3MF has 3 painted colours", len(np.unique(Sl)) == 3 and len(cols) == 3, str(cols))
    check("keyring hole kept open", "kept 1 enclosed hole" in r.stdout)
    with zipfile.ZipFile(td / "badge.3mf") as zf:
        model = zf.read("3D/Objects/object_1.model")
    check("paint_color encoding (not colorgroup)", b"paint_color=" in model and b"colorgroup" not in model)
    check("white part on white background stays solid", "SOLID" in r.stdout)
    ok, js = glb_info(td / "badge.glb")
    check("GLB header valid", ok)
    check("GLB one material per colour", len(js["materials"]) == 3, ", ".join(m["name"] for m in js["materials"]))
    stls = sorted((td / "stl").glob("*.stl"))
    check("one STL per colour", len(stls) == 3, ", ".join(p.name for p in stls))
    tot = 0.0
    for p in stls:
        v, f = read_stl(p); tot += volume(v, f)
        check(f"  {p.name} closed", open_edges(f) == 0)
    body = mesh_volume(V, F)
    check("STL volumes add up to the body", abs(tot - body) < 1e-3 * body, f"{tot:.2f} vs {body:.2f} mm3")

    # 2. the per-colour STLs go back through parts_to_3mf
    r = run(S / "parts_to_3mf.py", *[f"{p}:#{p.stem.split('_')[-1]}" for p in stls], "-o", td / "parts.3mf",
            "--glb", td / "parts.glb")
    check("parts_to_3mf merges the STLs", r.returncode == 0)
    V2, F2, S2, c2 = load_3mf(td / "parts.3mf")
    check("merged 3MF closed and 3 colours", open_edges(F2) == 0 and len(np.unique(S2)) == 3)

    # 3. transparent PNG with a DARK plate (Pillow's resize turns transparent pixels black: regression test)
    ta = Image.new("RGBA", (400, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(ta)
    d.rounded_rectangle((10, 10, 390, 190), 40, fill=(10, 10, 10, 255)); d.ellipse((150, 50, 250, 150), fill=(240, 240, 240, 255))
    ta.save(td / "transp.png")
    r = run(S / "image_to_3mf.py", td / "transp.png", "-o", td / "transp.3mf", "--width", 40, "--palette", "#0A0A0A,#F0F0F0")
    V3, F3, S3, _ = load_3mf(td / "transp.3mf")
    e3 = V3.max(0) - V3.min(0)
    check("transparent PNG keeps a black plate", r.returncode == 0 and e3[0] > 37, f"{e3[0]:.1f} mm wide")

    # 4. text -> 3MF, three colours, keyring tab
    r = run(S / "text_to_3mf.py", "HI", "-o", td / "hi.3mf", "--colors", "black,white,red", "--width", 40)
    check("text_to_3mf runs", r.returncode == 0)
    V4, F4, S4, c4 = load_3mf(td / "hi.3mf")
    e4 = V4.max(0) - V4.min(0)
    check("text plate = --width", abs(e4[0] - 40) < 0.6, f"{e4[0]:.2f} mm")
    check("text 3MF closed, 3 colours, hole", open_edges(F4) == 0 and len(np.unique(S4)) == 3
          and "kept 1 enclosed hole" in r.stdout)

    # 5. single-nozzle mode prints the swap heights
    r = run(S / "image_to_3mf.py", td / "badge.png", "-o", td / "swap.3mf", "--width", 60,
            "--palette", "#111111,#F5F5F5,#D62828", "--swap-step", 0.6)
    check("swap mode lists filament-change heights", r.returncode == 0 and "Z 3.00 mm" in r.stdout and "Z 3.60 mm" in r.stdout)

    # 6. export_glb on its own, and the design prompt
    r = run(S / "export_glb.py", td / "hi.3mf", td / "hi.glb")
    check("export_glb.py runs", r.returncode == 0 and glb_info(td / "hi.glb")[0])
    r = run(S / "design_prompt.py", "--object", "keychain", "--text", "ALEX", "--theme", "peacock",
            "--colors", "black,royal blue,golden yellow")
    check("design_prompt writes the prompt", r.returncode == 0 and '"ALEX"' in r.stdout and "#01387B" in r.stdout)
    r = run(S / "top_view.py", td / "hi.3mf", td / "hi_top.png")
    check("top_view renders", r.returncode == 0 and (td / "hi_top.png").stat().st_size > 1000)

print(f"\n{'ALL PASSED' if not fails else f'{fails} FAILED'}")
sys.exit(fails)
