"""review_crops.py: small pictures of one spot on a coloured mesh, for a reviewer (a person or a vision model).

One spot = three tiles, same camera, looking straight at the surface:  bare clay (zoom) | paint (zoom) | paint (3x wider, context).
The sculpted line shows in the clay tile; an edge of the paint that is not on it, or a colour past it, is what the owner circles.
Drawn with quick_render's no-shadow mode (about 0.1 s a tile).  import: Crops(V, F, L, pal).tiles(at, half_mm, px) -> PIL image
"""
import math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import quick_render as Q  # noqa: E402


def hexes(pal):
    """'skin=#E6BAA8,black=#..' or '#..,#..' or a JOB.yaml / palette json -> (names, hex list)"""
    import json
    s = str(pal)
    if s.lower().endswith(".json"):
        d = json.loads(Path(s).read_text()); return d["names"], d["hexes"]
    if s.lower().endswith((".yaml", ".yml")):
        import yaml
        names = list(yaml.safe_load(open(s, encoding="utf8"))["palette"].keys()); return names, Q.palette(s)
    parts = [x.strip() for x in s.split(",")]
    if "=" in parts[0]:
        return [x.split("=")[0] for x in parts], [x.split("=")[1] for x in parts]
    return [f"c{i}" for i in range(len(parts))], parts


class Crops:
    def __init__(s, V, F, L, pal, gold=-1):
        from scipy.spatial import cKDTree
        s.V = np.asarray(V, np.float32); s.F = np.asarray(F, np.int64); s.L = np.asarray(L).astype(int)
        s.clay = Q.Studio(s.V, s.F, s.L, ["#C9C9C6"] * max(len(pal), int(s.L.max()) + 1), -1)
        s.paint = Q.Studio(s.V, s.F, s.L, list(pal), gold)
        tri = s.V[s.F]; s.cen = tri.mean(1); n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        s.area = np.linalg.norm(n, axis=1) / 2; s.n = n / np.maximum(2 * s.area[:, None], 1e-20); s.tree = cKDTree(s.cen)

    def view(s, at, r=1.5):
        """yaw, elev that look straight at the surface round `at` (area-weighted normal within r mm), limited to what a person holding the figure sees"""
        i = s.tree.query_ball_point(np.asarray(at, float), r)
        if not i:
            i = [s.tree.query(np.asarray(at, float))[1]]
        n = (s.n[i] * s.area[i][:, None]).sum(0); n /= max(np.linalg.norm(n), 1e-9)
        yaw = math.degrees(math.atan2(-n[0], -n[1])) if abs(n[2]) < .98 else 0.
        return yaw, float(np.clip(math.degrees(math.asin(np.clip(n[2], -1, 1))), -55, 65))

    def tile(s, studio, at, half, px, yaw, elev):
        b = [at[0] - half, at[0] + half, at[1] - half, at[1] + half, at[2] - half, at[2] + half]
        try:
            return studio.shot(yaw, b, px, px, margin=-.25, elev=elev, fast=True)
        except Exception:  # noqa: BLE001  (no vertex in the box)
            return Image.new("RGB", (px, px), "#808080")

    def tiles(s, at, half=3.0, px=320, view=None, label=None, mark=True):
        yaw, elev = view or s.view(at, max(1.5, half / 2))
        ims = [s.tile(s.clay, at, half, px, yaw, elev), s.tile(s.paint, at, half, px, yaw, elev), s.tile(s.paint, at, 3 * half, px, yaw, elev)]
        o = Image.new("RGB", (3 * px, px), "white"); d = ImageDraw.Draw(o)
        for k, m in enumerate(ims):
            o.paste(m, (k * px, 0))
            if mark:                                           # corner ticks of the middle third (zoom tiles) / the zoom window (context tile): no ring over the spot
                c = px / 2; q = px / 6 if k < 2 else px / 6; t = px / 40
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        x, y = k * px + c + sx * q, c + sy * q
                        d.line([x, y, x - sx * t, y], fill="#00C8FF", width=1); d.line([x, y, x, y - sy * t], fill="#00C8FF", width=1)
        if label:
            d.rectangle([0, 0, 9 * len(label) + 8, 16], fill="white"); d.text((4, 2), label, fill="black")
        return o
