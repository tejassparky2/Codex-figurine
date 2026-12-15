"""eye_sheet.py: lit close-ups of each EYE (and optional other face parts) of several paints, for the owner to compare.

Owner 2026-12-15: eye corners must be judged at print scale and from the sides (lit, not flat).  One row per
(eye, yaw), one column per paint.  The face frame (view direction, landmarks on the mesh) comes from a face_features
report (--report R.json, written by `face_features.py ... --report`), so no face finder runs here.
usage: python scripts/qa/eye_sheet.py OUT.jpg --palette "skin=#..,black=#..,..." --report R.json
           --paint name=A.npz name=B.npz ...  [--ppm 120] [--yaws 0,-35,35] [--parts eyes|eyes,brows,temples] [--face 0]
Each paint npz carries its own v, f, l (meshes may differ: cut / refined).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))
sys.path.insert(0, str(ROOT / "scripts" / "auto"))

EYE = dict(R=[33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246],
           L=[362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398])
BROW = dict(R=[70, 63, 105, 66, 107, 55, 65, 52, 53, 46], L=[300, 293, 334, 296, 336, 285, 295, 282, 283, 276])


def rot_yaw(d, deg, up=(0, 0, 1.0)):
    """turn a view direction about the world up axis."""
    a = np.radians(deg); up = np.asarray(up, float)
    d = np.asarray(d, float)
    return d * np.cos(a) + np.cross(up, d) * np.sin(a) + up * (up @ d) * (1 - np.cos(a))


def lit(part, ids, fr, hexes):
    """filament colours, key light from upper left of the camera + ambient (owner: lit previews, not flat)."""
    pal = np.array([[int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)] for h in hexes] + [[255, 0, 255]] * 64, float)
    ok = ids >= 0
    img = np.full(ids.shape + (3,), 242.0)
    f = ids[ok]
    col = pal[np.clip(part.L[f], 0, len(pal) - 1)]
    n = part.normal[f]
    n = np.where((n @ fr["d"])[:, None] > 0, -n, n)
    light = -fr["d"] + 0.55 * fr["u"] - 0.35 * fr["s"]; light /= np.linalg.norm(light)
    k = 0.38 + 0.62 * np.clip(n @ light, 0, 1)
    img[ok] = col * k[:, None]
    return np.clip(img, 0, 255).astype(np.uint8)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out"); ap.add_argument("--palette", required=True); ap.add_argument("--report", default=None)
    ap.add_argument("--paint", nargs="+", required=True); ap.add_argument("--ppm", type=float, default=120.0)
    ap.add_argument("--yaws", default="0,-35,35"); ap.add_argument("--parts", default="eyes"); ap.add_argument("--face", type=int, default=0)
    ap.add_argument("--title", default="")
    ap.add_argument("--spots", nargs="*", default=None, help="body close-ups instead of eyes: name=x,y,z,half_width_mm "
                    "(no --report needed; view --front-d, --yaws and --elevs; elev > 0 looks UP from below: undersides)")
    ap.add_argument("--front-d", default="0,1,0", help="view direction of the front camera (mesh frame)")
    ap.add_argument("--elevs", default="0")
    a = ap.parse_args(argv)
    from PIL import Image, ImageDraw
    import clay_parts as CP
    from qa_az import render as RD
    from qa_az.core import Palette
    hexes = list(Palette.parse(a.palette).hexes)
    views = []
    if a.spots is not None:
        d0 = np.array([float(x) for x in a.front_d.split(",")]); d0 /= np.linalg.norm(d0); up = np.array([0, 0, 1.0])
        for sp in a.spots:
            n_, v_ = sp.split("=", 1); x_ = [float(t) for t in v_.split(",")]
            views.append((n_, np.array(x_[:3]), x_[3], 0.75 * x_[3]))
        parts_ = []
    else:
        rep = json.loads(Path(a.report).read_text())
        f = [x for x in rep["faces"] if "landmarks_3d" in x][a.face]
        lm = f["landmarks_3d"]; d0 = np.asarray(f["view_d"], float); iod = f["iod_mm"]
        up = np.asarray(f.get("up", [0, 0, 1]), float)
        parts_ = a.parts.split(",")
    for part in parts_:
        if part == "eyes":
            for side in ("R", "L"):
                p = np.array([lm[i] for i in EYE[side] if lm[i] is not None])
                w = np.ptp(p @ np.cross(d0, up) / np.linalg.norm(np.cross(d0, up)))
                views.append((f"eye {side}", p.mean(0), max(0.5 * w + 0.7, 0.34 * iod), max(0.32 * w + 0.55, 0.24 * iod)))
        elif part == "brows":
            p = np.array([lm[i] for s in ("R", "L") for i in BROW[s] if lm[i] is not None])
            views.append(("brows", p.mean(0), 0.75 * iod, 0.3 * iod))
    meshes = []
    for s in a.paint:
        n, path = s.split("=", 1)
        P = CP.load_part(path)
        meshes.append((n, P, RD.EmbreeIds(P.V, P.F)))
    strips = []
    for name, c, hw, hh in views:
        for yaw, el in [(float(x), float(e)) for e in a.elevs.split(",") for x in a.yaws.split(",")]:
            d = rot_yaw(d0, yaw, up)
            if el:
                d = d + np.tan(np.radians(el)) * up; d /= np.linalg.norm(d)
            tiles = []
            for n, P, E in meshes:
                ids, fr = RD.ortho(E, P, d, c, hw, hh, a.ppm)
                tiles.append((n, lit(P, ids, fr, hexes)))
            W_ = sum(t[1].shape[1] + 4 for t in tiles); H_ = tiles[0][1].shape[0]
            st = Image.new("RGB", (W_, H_ + 18), (255, 255, 255)); dr = ImageDraw.Draw(st); x = 0
            for n, im in tiles:
                st.paste(Image.fromarray(im), (x, 18)); dr.text((x + 4, 3), f"{n} | {name} yaw {yaw:+.0f} elev {el:+.0f} | {a.ppm:.0f} px/mm", fill=(0, 0, 0)); x += im.shape[1] + 4
            strips.append(st)
    W_ = max(s.width for s in strips)
    top = 22 if a.title else 0
    sheet = Image.new("RGB", (W_, sum(s.height for s in strips) + top), (255, 255, 255)); y = top
    if a.title:
        ImageDraw.Draw(sheet).text((6, 5), a.title, fill=(0, 0, 0))
    for s in strips:
        sheet.paste(s, (0, y)); y += s.height
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); sheet.save(a.out, quality=92)
    print(a.out, sheet.size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
