"""r3h_design.jpg: the designed outline on the lit clay (yellow, control points red) + each side's curve mirrored in
the face mid-plane onto the other side (cyan) = the mirror check.  usage: h2_design_sheet.py IN.npz SPEC.json OUT.jpg"""
import sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts"))
import beard_outline as bo  # noqa: E402
z = np.load(sys.argv[1]); spec = json.load(open(sys.argv[2])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
cam, win, ppm = spec["camera"], spec["window"], spec["ppm"]
C = V[F].mean(1); sel = np.flatnonzero((C[:, 0] > win[0] - 1) & (C[:, 0] < win[1] + 1) & (C[:, 2] > win[2] - 1) & (C[:, 2] < win[3] + 1))
hm, ids = bo.raster(V, F[sel], cam, win, ppm); ok = ids >= 0; regs = bo.resolve(spec, hm)
_, ind = ndi.distance_transform_edt(~ok, return_indices=True); hf = np.where(ok, hm, hm[ind[0], ind[1]])
gy, gx = np.gradient(ndi.gaussian_filter(hf, 0.03 * ppm)); n = np.stack([-gx * ppm, gy * ppm, np.ones_like(gx)], -1)
n /= np.linalg.norm(n, axis=-1, keepdims=True); sh = np.clip(n @ np.array([-0.35, 0.45, 0.82]), 0, 1)
clay = np.stack([(60 + 180 * sh).astype(np.uint8)] * 3, -1)
lab = L[sel[np.maximum(ids, 0)]]; m = ok & (lab == 1); e = m & ~ndi.binary_erosion(m); clay2 = clay.copy(); clay2[e] = (255, 60, 60)
tiles = []
for a, t in ((clay, "designed outline on the clay (yellow), mirrored other side (cyan)"), (clay2, "+ r3g black edge (red)")):
    im = Image.fromarray(a); d = ImageDraw.Draw(im)
    for r in regs:
        if r["name"].startswith("cheek"):
            em = bo.mirror_uv(r["edge"], hm, cam, win, ppm, spec["mirror"])
            d.line([tuple(p) for p in bo.uv2px(em, win, ppm) + 0.5], fill=(0, 230, 255), width=2)
    for r in regs:
        d.line([tuple(p) for p in bo.uv2px(r["edge"], win, ppm) + 0.5], fill=(255, 220, 0), width=3)
        for p in bo.uv2px(np.asarray(r["curve"], float), win, ppm) + 0.5:
            d.ellipse((p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4), outline=(255, 0, 0), width=2)
    d.rectangle((0, 0, 10 + 7 * len(t), 18), fill=(255, 255, 255)); d.text((4, 4), t, fill=(200, 0, 0)); tiles.append(im)
w, h = tiles[0].size; out = Image.new("RGB", (w, 2 * h)); out.paste(tiles[0], (0, 0)); out.paste(tiles[1], (0, h)); out.save(sys.argv[3], quality=92)
print(json.dumps(bo.mirror_report(spec, regs, hm)))
