"""trace S (her saree top edge on the back and right flank): S1 = the left band's lower (panel-side) crease from her
left shoulder to the apex; S2 = the drapery top from the apex round her right flank to the front boundary.
usage: run_trace.py in.npz out_prefix"""
import sys, json, time
sys.path.insert(0, "projects/couple_green_saree/color_r1/back"); sys.path.insert(0, "projects/couple_green_saree/color_r1/work")
import numpy as np
from PIL import Image, ImageDraw
import chart, trace
from relief import relief
t0 = time.time()
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); P = z["person"]
c = V[F].mean(1)
sel = P == 1
ch = trace.roll(chart.chart(V, F, sel))
m = sel & (c[:, 2] > 100) & (c[:, 2] < 168)
rv_ = relief(V, F, m, 30)
rf = np.nanmean(rv_[F], 1); rf[~m] = 0
J = json.load(open("projects/couple_green_saree/color_r1/back/anchors.json"))
out = {}
for name, A in J.items():
    if name.startswith("_"):
        continue
    G, path, dev = trace.trace(ch, rf, A["pts"], A.get("corridor", 0.8), A.get("sigma", 0.4))
    out[name] = dict(P=G.tolist(), path=path.tolist(), dev=dev)
    print(f"{name}: {len(G)} pts, {0.02 * len(G):.1f} mm, smoothing max dev {dev:.3f} mm")
json.dump({k: dict(P=v["P"], dev=v["dev"]) for k, v in out.items()}, open(sys.argv[2] + ".json", "w"))
# overlay on the relief chart
ids = ch["ids"]; ok = ids >= 0
img = np.full(ids.shape + (3,), 255, np.uint8)
sh = np.clip(0.5 + rf[ids[ok]] * 3, 0.15, 1.0); img[ok] = (np.stack([sh] * 3, 1) * 255).astype(np.uint8)
lab = np.full(ids.shape + (3,), 255, np.uint8)
pal = np.array([[230, 186, 168], [20, 20, 20], [240, 240, 240], [255, 204, 51], [0, 181, 27], [187, 29, 17]], np.uint8)
lab[ok] = pal[L[ids[ok]]]
for name, v in out.items():
    for i, j in v["path"]:
        img[i, j] = (255, 0, 255); lab[i, j] = (0, 0, 255)
im = Image.fromarray(np.concatenate([img, lab], 0)); d = ImageDraw.Draw(im)
for k in range(2):
    for t in range(0, 360, 30):
        x = int(t / 0.4); d.line((x, k * ids.shape[0], x, k * ids.shape[0] + 8), fill=(255, 0, 0)); d.text((x + 2, k * ids.shape[0] + 2), str(t), fill=(255, 0, 0))
im.save(sys.argv[2] + ".png")
print(f"{time.time() - t0:.1f} s")
