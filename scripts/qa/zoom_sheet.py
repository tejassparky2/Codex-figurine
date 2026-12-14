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
    ap.add_argument("--face", type=int, default=None); ap.add_argument("--clay", action="store_true"); ap.add_argument("--line-sigma", type=float, default=0.12)
    ap.add_argument("--line-scale", type=float, default=1.5, help="1/mm at full colour"); ap.add_argument("--rows", help="comma list of row name starts, e.g. eye,forehead"); ap.add_argument("--max-w", type=int, default=420)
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
        if len(L) != len(P.F):                                  # a method that cut triangles: its own mesh
            Q = CP.load_part(p); paints.append((n, L, Q, RD.EmbreeIds(Q.V, Q.F))); continue
        paints.append((n, L, None, None))
    det, mp = FF._detector()
    E = RD.EmbreeIds(P.V, P.F)
    faces = sorted(FF.find_faces(RD, E, P, rgb, det, mp, lambda *_: None), key=lambda f: f["p"][0])
    if a.face is not None:
        faces = faces[a.face:a.face + 1]
    L0 = P.L.copy(); strips = []; kcache = {}
    for fi, f in enumerate(faces):
        got = FF.face_view(RD, E, P, rgb, det, mp, f, 16.0)
        yaw0 = got[4] if got else 0
        for name, yaw, (ox, oz), hw in rows_for(f):
            if a.rows and not any(name.startswith(r) for r in a.rows.split(",")):
                continue
            d0 = RD.view_dir(yaw0 + yaw, 0)
            side = np.cross(d0, [0, 0, 1.0]); side /= np.linalg.norm(side)
            c = f["p"] + side * ox * f["iod"] * (-1 if side[0] < 0 else 1) + np.array([0, 0, oz * f["iod"]])
            h = hw * f["iod"]
            ppm = min(a.ppm, a.max_w / (2 * h))
            tiles = []
            img, ids, fr = FF._tex_render(RD, E, P, rgb, d0, c, h, h * 0.75, ppm)
            tiles.append(("texture", img))
            if a.clay:                                           # the grey sculpt: where the clay itself has an edge
                Lk = P.L; P.L = np.zeros(len(P.F), np.int64)
                tiles.append(("clay", RD.shade(P, ids, fr, ["#B8B8B8"]))); P.L = Lk
                # clay lines at eye scale: blue = valley (foot of a raised part), red = ridge
                import clay_lines as CL
                okp = ids >= 0
                if fi not in kcache:
                    r_ = 3.0 * f["iod"]
                    Q, box = CL.crop(P, f["p"] - r_, f["p"] + r_)
                    kk = np.zeros(len(P.F)); kk[box] = CL.curvature(Q, a.line_sigma)[0]; kcache[fi] = kk
                kv = kcache[fi][np.clip(ids, 0, None)]
                im = np.full(ids.shape + (3,), 235, np.uint8)
                t_ = np.clip(kv / a.line_scale, -1, 1)
                col = np.stack([200 - 200 * np.clip(-t_, 0, 1), 200 - 200 * np.abs(t_), 200 - 200 * np.clip(t_, 0, 1)], -1)
                im[okp] = col[okp].astype(np.uint8)
                tiles.append((f"clay lines s{a.line_sigma}", im))
            for n, L, Q, EQ in paints:
                if Q is None:
                    P.L = L; tiles.append((n, RD.shade(P, ids, fr, hexes)))
                else:
                    ids2, fr2 = RD.ortho(EQ, Q, d0, c, h, h * 0.75, ppm); tiles.append((n, RD.shade(Q, ids2, fr2, hexes)))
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
