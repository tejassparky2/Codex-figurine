"""color_v8: art | model (joined, front, flat filament colours) side by side.  usage: r_artcmp.py model.npz OUT.jpg [ART]"""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, rv
from PIL import Image
z = np.load(sys.argv[1]); V = z["v"].astype(np.float32)
lk = rv.Look(V, z["f"].astype(np.int64), z["l"].astype(np.int16))
lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2
half = float(max(hi[0] - lo[0], hi[2] - lo[2]) / 2 * 1.04)
img, _ = lk.shot(np.array([c[0], c[1], c[2]]), half, 0, 0, 1000, mode="flat")
img = rv.label(img, "model y0 (filament colours)").convert("RGB")
art = Image.open(sys.argv[3] if len(sys.argv) > 3 else H.parent / "approved/couple_photo_v8_front_4k.png").convert("RGB")
art = art.resize((int(art.width * img.height / art.height), img.height))
out = Image.new("RGB", (art.width + img.width, img.height), "white")
out.paste(art, (0, 0)); out.paste(img, (art.width, 0)); out.save(sys.argv[2], quality=90); print("ok", out.size)
