"""model_look.py MESH.npz OUT.jpg [--shot name:yaw,elev:x,y,z:half ...] : a new Tripo model from 8 sides, clay | its own texture colours, for counting arms, hands, fingers
and ears of every person BEFORE it is accepted (family of 4, 2026-12-22: a missing arm was seen only after printing).  With --shot: close-ups instead, clay | texture.
--check projects/JOB/model_check.json --people boy,dad : also writes the list to fill in by LOOKING at the sheets (owner 2026-12-23, back of the family of 4: "Back is worst from next please
check model hands everything in tripo itself if it's not there we will give front and back input to tripo").  scripts/quick_start.py refuses to start colouring until every line says ok."""
import argparse, json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import npz_store  # noqa: F401,E402
import quick_render as Q  # noqa: E402


ITEMS = ("left arm: shoulder to hand, traced from behind", "right arm: shoulder to hand, traced from behind", "left hand: 5 fingers", "right hand: 5 fingers", "ears", "legs and feet",
         "back of the hair", "back of the clothes, straps, bag", "where this person touches the others: nothing cut off or melted")


def open_lines(path):
    """what still stops a new model: lines not looked at, or not ok"""
    d = json.loads(Path(path).read_text(encoding="utf-8")); return [f"{w}: {i} -> {v or 'not looked at'}" for w, L in d["people"].items() for i, v in L.items() if not str(v or "").lower().startswith("ok")]


def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("mesh"); ap.add_argument("out"); ap.add_argument("--shot", action="append", default=[]); ap.add_argument("--px", type=int, default=0); ap.add_argument("--check"); ap.add_argument("--people", default="person"); a = ap.parse_args()
    if a.check and not Path(a.check).exists():
        Path(a.check).write_text(json.dumps({"how": "write ok + what you saw, or missing + what; anything missing = no colouring, no repair: ask the owner for a new Tripo run with FRONT + BACK pictures", "people": {w: dict.fromkeys(ITEMS) for w in a.people.split(",")}}, indent=1), encoding="utf-8"); print("fill in", a.check)
    z = np.load(a.mesh); V, F = z["v"].astype(np.float32), z["f"].astype(np.int64); c = z["rgb"].astype(float); c = (c * 255 if c.max() <= 1 else c)[:, :3]; c = c[F].mean(1) if len(c) == len(V) != len(F) else c
    im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8).reshape(1, -1, 3)).quantize(32, method=Image.Quantize.MEDIANCUT); l = np.asarray(im).ravel().astype(int)     # the renderer takes 32 colours
    pal = ["#%02X%02X%02X" % tuple(im.getpalette()[3 * k:3 * k + 3]) for k in range(int(l.max()) + 1)]
    clay, tex = Q.Studio(V, F, np.zeros(len(F), int), ["#C9C9C6"], -1), Q.Studio(V, F, l, pal, -1); lo, hi = V.min(0), V.max(0)
    if a.shot:
        px = a.px or 560; T = []
        for s in a.shot:
            n, ye, p, h = s.split(":"); y, e = map(float, ye.split(",")); p = np.array([float(t) for t in p.split(",")]); h = float(h); b = [p[0] - h, p[0] + h, p[1] - h, p[1] + h, p[2] - h, p[2] + h]
            T.append((f"{n} yaw {y:g} elev {e:g}", [S.shot(y, b, px, px, margin=-.25, elev=e, fast=True) for S in (clay, tex)]))
        cols = 2; o = Image.new("RGB", (cols * (2 * px + 8), -(-len(T) // cols) * px), "white")
        for k, (n, im) in enumerate(T):
            x, y = (k % cols) * (2 * px + 8), (k // cols) * px; o.paste(im[0], (x, y)); o.paste(im[1], (x + px, y)); ImageDraw.Draw(o).text((x + 6, y + 4), n, fill="red")
    else:
        W = 470; H = int(W * max(1., (hi[2] - lo[2]) / max(np.linalg.norm((hi - lo)[:2]), 1) * 1.05)); o = Image.new("RGB", (4 * W, 4 * H), "white")
        for k, y in enumerate((0, 45, 90, 135, 180, -135, -90, -45)):
            for j, S in enumerate((clay, tex)):
                o.paste(S.shot(y, None, W, H, fast=True), ((k % 4) * W, (2 * (k // 4) + j) * H)); ImageDraw.Draw(o).text(((k % 4) * W + 6, (2 * (k // 4) + j) * H + 4), f"yaw {y}", fill="red")
    o.save(a.out, quality=92); print(a.out, o.size)


if __name__ == "__main__": main()
