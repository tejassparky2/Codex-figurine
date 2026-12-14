"""zoom_sheet.py: zoomed review crops of every face, one row per part, one column per source.

Owner 2026-12-15: "verify with all source with zooming each parts and inspecting clearly".
Rows (per face found by MediaPipe on the texture): eyes+brows, right eye, left eye, mouth, forehead hairline,
temple at yaw -50, temple at yaw +50.  Columns: texture | each coloured npz given (same mesh, key `l`).
usage: python scripts/qa/zoom_sheet.py MESH.npz OUT.jpg --palette "skin=#..,..." --paint name=FILE.npz [name=FILE.npz ...]
       [--ppm 60] [--face N]
MESH.npz carries v, f, l and frgb/rgb (its own `l` is shown when listed as --paint name=MESH.npz).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))
sys.path.insert(0, str(ROOT / "scripts" / "auto"))


def rows_for(f):
    """(name, yaw, offset in eye distances (x, z), half width in eye distances)"""
    return [("eyes+brows", 0, (0, 0.15), 1.1), ("eye R", 0, (-0.5, 0.1), 0.45), ("eye L", 0, (0.5, 0.1), 0.45),
            ("mouth", 0, (0, -1.0), 0.6), ("forehead hairline", 0, (0, 1.0), 1.1),
            ("temple yaw-50", -50, (0, 0.5), 1.0), ("temple yaw+50", 50, (0, 0.5), 1.0)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mesh"); ap.add_argument("out"); ap.add_argument("--palette", required=True)
    ap.add_argument("--paint", nargs="+", required=True); ap.add_argument("--ppm", type=float, default=60.0)
    ap.add_argument("--face", type=int, default=None); ap.add_argument("--max-w", type=int, default=420)
    a = ap.parse_args(argv)
    from PIL import Image, ImageDraw
    import clay_parts as CP
    import face_features as FF
    from qa_az import render as RD
    from qa_az.core import Palette
    pl = Palette.parse(a.palette); hexes = list(pl.hexes)
    P = CP.load_part(a.mesh); z = np.load(a.mesh)
    rgb = (z["frgb"] if "frgb" in z.files else z["rgb"]).astype(np.float64)
    paints = []
    for s in a.paint:
        n, p = s.split("=", 1); L = np.load(p)["l"].astype(np.int64)
        if len(L) != len(P.F):
            print(f"  {n}: different mesh ({len(L)} faces), skipped"); continue
        paints.append((n, L))
    det, mp = FF._detector()
    E = RD.EmbreeIds(P.V, P.F)
    faces = sorted(FF.find_faces(RD, E, P, rgb, det, mp, lambda *_: None), key=lambda f: f["p"][0])
    if a.face is not None:
        faces = faces[a.face:a.face + 1]
    L0 = P.L.copy(); strips = []
    for fi, f in enumerate(faces):
        got = FF.face_view(RD, E, P, rgb, det, mp, f, 16.0)
        yaw0 = got[4] if got else 0
        for name, yaw, (ox, oz), hw in rows_for(f):
            d0 = RD.view_dir(yaw0 + yaw, 0)
            side = np.cross(d0, [0, 0, 1.0]); side /= np.linalg.norm(side)
            c = f["p"] + side * ox * f["iod"] * (-1 if side[0] < 0 else 1) + np.array([0, 0, oz * f["iod"]])
            h = hw * f["iod"]
            ppm = min(a.ppm, a.max_w / (2 * h))
            tiles = []
            img, ids, fr = FF._tex_render(RD, E, P, rgb, d0, c, h, h * 0.75, ppm)
            tiles.append(("texture", img))
            for n, L in paints:
                P.L = L; tiles.append((n, RD.shade(P, ids, fr, hexes)))
            P.L = L0
            W_ = sum(t[1].shape[1] for t in tiles); H_ = tiles[0][1].shape[0]
            st = Image.new("RGB", (W_, H_ + 16), (255, 255, 255)); dr = ImageDraw.Draw(st); x = 0
            for n, im in tiles:
                st.paste(Image.fromarray(im), (x, 16)); dr.text((x + 4, 2), f"face {fi} {name} | {n} | {ppm:.0f} px/mm", fill=(0, 0, 0)); x += im.shape[1]
            strips.append(st)
    if not strips:
        print("no faces found"); return 1
    W_ = max(s.width for s in strips)
    sheet = Image.new("RGB", (W_, sum(s.height for s in strips)), (255, 255, 255)); y = 0
    for s in strips:
        sheet.paste(s, (0, y)); y += s.height
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); sheet.save(a.out, quality=90)
    print(a.out, sheet.size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
