"""Owner question picture: chest ridge collar->button. art crop | clay | colour."""
import sys, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from PIL import Image, ImageDraw
z = np.load("figure_a10.npz"); V, F = z["v"].astype(float), z["f"].astype(np.int64); L = z["l"].astype(np.int16).copy(); L[L == 5] = 3
lo, hi = V.min(0), V.max(0); H = hi[2] - lo[2]; c = (lo + hi) / 2
p = c.copy(); p[2] = hi[2] - H * float(sys.argv[1]); p[0] += float(sys.argv[2]); half = H * float(sys.argv[3])
col = rv.Look(V, F, L).shot(p, half, yaw=0, elev=0, W=700, mode="lit")[0]
clay = rv.Look(V, F, np.zeros(len(F), np.int16), hexes=["#B9B9B9"]).shot(p, half, yaw=0, elev=0, W=700, mode="lit")[0]
T = Image.new("RGB", (1400, col.size[1]), "white"); T.paste(clay, (0, 0)); T.paste(col, (700, 0))
d = ImageDraw.Draw(T); d.text((10, 10), "CLAY", fill="red"); d.text((710, 10), "NOW", fill="red")
T.save("renders/chest_question.png"); print("ok")
