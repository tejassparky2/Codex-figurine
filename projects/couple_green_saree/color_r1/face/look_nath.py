"""nath v1 vs v2 sheet next to the customer photo crop: rows = version, columns = yaw 0 / +35 / -35 / +60 / el -35 / el +35
(lit gold on skin) + the photo.  usage: look_nath.py v1.npz v2.npz out.png   (s0 outputs: v, f, nath)"""
import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import json, numpy as np, rv
from PIL import Image
C = "projects/couple_green_saree/color_r1/"
fr = json.load(open(C + "work/frames.json"))
B = fr["bride"]; o, R, U = (np.asarray(B[q], float) for q in ("origin", "right", "up"))
pn = o + U * -3.5 + R * 1.4
ph = Image.open(C + "work/cust_nose.png").convert("RGB").resize((330, 330))
tl = []
for path in sys.argv[1:3]:
    z = np.load(path); V = z["v"]; F = z["f"]; n = z["nath"]
    c = V[F].mean(1); keep = np.linalg.norm(c - pn, axis=1) < 12
    L = np.where(n, 3, 0).astype(np.int16)
    lk = rv.Look(V, F[keep], L[keep])
    nm = path.split("/")[-1].replace(".npz", "")
    for yaw, el in ((12.7, 0), (47.7, 0), (-22.3, 0), (72.7, 0), (12.7, -35), (12.7, 35)):
        tl.append(rv.label(lk.shot(pn, 3.6, yaw, el, 330, mode="lit")[0], f"{nm} yaw {yaw - 12.7:+.0f} el {el}"))
    tl.append(rv.label(ph, "customer photo"))
rv.grid(tl, 7).save(sys.argv[3]); print(sys.argv[3])
