"""r3j probe: labels | lit clay with label edges | clay, mm grid, in any ortho camera with elevation (brush_gold shown as gold).
usage: j1_probe.py IN.npz OUT.png CAM u0,u1,v0,v1 PPM [--tiles vis,edge,clay] [--design SPEC.json]
CAM = "YAW,EL" (world, like rv.py) | bride (her face frame)"""
import sys, json, math
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
J = Path(__file__).resolve().parents[2]; ROOT = J.parents[1]; sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(J / "color_r3i/tools"))
import beard_outline as bo
from i0_probe import PAL, probe
def cam_of(s):
    if s == "bride": f = json.load(open(J / "color_r1/work/frames.json"))["bride"]; return {k: f[k] for k in ("origin", "right", "up", "normal")}
    y, e = (math.radians(float(x)) for x in s.split(","))
    d = np.array([math.sin(y) * math.cos(e), math.cos(y) * math.cos(e), -math.sin(e)]); r = np.array([math.cos(y), -math.sin(y), 0.0])
    return {"origin": [0, 0, 0], "right": r.tolist(), "up": np.cross(r, d).tolist(), "normal": (-d).tolist()}
def load(p):
    z = np.load(p); L = z["l"].astype(np.int64).copy()
    if "brush_gold" in z.files: L[z["brush_gold"].astype(bool)] = 6
    return z["v"].astype(float), z["f"].astype(np.int64), L
if __name__ == "__main__":
    a = sys.argv[1:]; tl = "vis,edge,clay"; ds = None
    if "--tiles" in a: i = a.index("--tiles"); tl = a[i + 1]; a = a[:i] + a[i + 2:]
    if "--design" in a: i = a.index("--design"); ds = json.load(open(a[i + 1])); a = a[:i] + a[i + 2:]
    V, F, L = load(a[0]); win = [float(t) for t in a[3].split(",")]; ppm = int(a[4])
    hm, fid, lab, vis, clay = probe(V, F, L, cam_of(a[2]), win, ppm); c2 = clay.copy()
    for k, col in ((1, (255, 40, 40)), (2, (0, 160, 255)), (4, (200, 0, 255)), (5, (255, 140, 0)), (6, (255, 230, 0))):
        m = lab == k; c2[m & ~ndi.binary_erosion(m)] = col
    out = []
    for n in tl.split(","):
        im = Image.fromarray({"vis": vis, "edge": c2, "clay": clay}[n]); d = ImageDraw.Draw(im)
        st = 1 if (win[1] - win[0]) <= 16 else (2 if (win[1] - win[0]) <= 40 else 5)
        for t in np.arange(np.ceil(win[0] / st) * st, win[1], st):
            x = (t - win[0]) * ppm; d.line([(x, 0), (x, im.height if t % (5 * st) == 0 else 6)], fill=(90, 90, 255)); d.text((x + 2, 6), f"{t:g}", fill=(0, 0, 255))
        for t in np.arange(np.ceil(win[2] / st) * st, win[3], st):
            y = (win[3] - t) * ppm; d.line([(0, y), (im.width if t % (5 * st) == 0 else 6, y)], fill=(90, 90, 255)); d.text((8, y - 5), f"{t:g}", fill=(0, 0, 255))
        if ds:
            for r in bo.resolve(ds, hm):
                if len(r["edge"]): d.line([tuple(p) for p in bo.uv2px(r["edge"], win, ppm) + 0.5], fill=(255, 0, 0), width=2)
        out.append(im)
    w, h = out[0].size; o = Image.new("RGB", (w * len(out), h))
    for i, t in enumerate(out): o.paste(t, (i * w, 0))
    o.save(a[1]); print(o.size)
