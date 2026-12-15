"""r3i probe: labels | lit clay with label edges, mm ticks, in any ortho camera.
usage: i0_probe.py IN.npz OUT.png CAM u0,u1,v0,v1 PPM [zoom]   CAM = front (hero, u = world x, v = world z) | bride (her face frame)"""
import sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts"))
import beard_outline as bo  # noqa: E402
J = Path(__file__).resolve().parents[2]
def cam_of(name):
    if name == "front":
        return {"origin": [0, 0, 0], "right": [1, 0, 0], "up": [0, 0, 1], "normal": [0, -1, 0]}
    if name.startswith("yaw"):       # world yaw like rv.py: camera looks along d = (sin a, cos a, 0)
        import math
        a = math.radians(float(name[3:])); d = [math.sin(a), math.cos(a), 0.0]
        return {"origin": [0, 0, 0], "right": [d[1], -d[0], 0.0], "up": [0, 0, 1], "normal": [-d[0], -d[1], 0.0]}
    return {k: json.load(open(J / "color_r1/work/frames.json"))[name][k] for k in ("origin", "right", "up", "normal")}
PAL = np.array([(230, 186, 168), (25, 25, 25), (250, 250, 250), (141, 73, 49), (133, 76, 131), (214, 120, 66), (239, 193, 58), (187, 29, 17)], np.uint8)
def probe(V, F, L, cam, win, ppm):
    o, R, U = (np.asarray(cam[k], float) for k in ("origin", "right", "up")); C = V[F].mean(1); u = (C - o) @ R; v = (C - o) @ U
    sel = np.flatnonzero((u > win[0] - 1) & (u < win[1] + 1) & (v > win[2] - 1) & (v < win[3] + 1))
    hm, ids = bo.raster(V, F[sel], cam, win, ppm); ok = ids >= 0; fid = np.where(ok, sel[np.maximum(ids, 0)], -1)
    lab = np.where(ok, L[np.maximum(fid, 0)], -1)
    _, ind = ndi.distance_transform_edt(~ok, return_indices=True); hf = np.where(ok, hm, hm[ind[0], ind[1]])
    gy, gx = np.gradient(ndi.gaussian_filter(hf, 0.03 * ppm)); n = np.stack([-gx * ppm, gy * ppm, np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True); sh = np.clip(n @ np.array([-0.35, 0.45, 0.82]), 0, 1)
    clay = np.stack([(60 + 180 * sh).astype(np.uint8)] * 3, -1); clay[~ok] = 255
    vis = np.full(lab.shape + (3,), 205, np.uint8); vis[ok] = PAL[lab[ok]]
    return hm, fid, lab, vis, clay
if __name__ == "__main__":
    z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    win = [float(t) for t in sys.argv[4].split(",")]; ppm = int(sys.argv[5]); zm = int(sys.argv[6]) if len(sys.argv) > 6 else 1
    hm, fid, lab, vis, clay = probe(V, F, L, cam_of(sys.argv[3]), win, ppm)
    c2 = clay.copy()
    for k, col in ((1, (255, 40, 40)), (2, (0, 160, 255)), (4, (200, 0, 255)), (5, (255, 140, 0)), (6, (255, 230, 0))):
        m = lab == k; c2[m & ~ndi.binary_erosion(m)] = col
    tiles = []
    for a in (vis, c2, clay)[:int(__import__("os").environ.get("TILES", 3))]:
        im = Image.fromarray(a).resize((a.shape[1] * zm, a.shape[0] * zm), Image.LANCZOS); d = ImageDraw.Draw(im)
        st = 1 if (win[1] - win[0]) <= 16 else (2 if (win[1] - win[0]) <= 40 else 5)
        for t in np.arange(np.ceil(win[0] / st) * st, win[1], st):
            x = (t - win[0]) * ppm * zm; d.line([(x, 0), (x, 6)], fill=(0, 0, 255)); d.text((x + 2, 6), f"{t:g}", fill=(0, 0, 255))
        for t in np.arange(np.ceil(win[2] / st) * st, win[3], st):
            y = (win[3] - t) * ppm * zm; d.line([(0, y), (6, y)], fill=(0, 0, 255)); d.text((8, y - 5), f"{t:g}", fill=(0, 0, 255))
        tiles.append(im)
    w, h = tiles[0].size; out = Image.new("RGB", (w * len(tiles), h))
    for i, t in enumerate(tiles): out.paste(t, (i * w, 0))
    out.save(sys.argv[2]); print(out.size)
