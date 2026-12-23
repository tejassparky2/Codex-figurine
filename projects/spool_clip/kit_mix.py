"""kit_mix.py OUT.npz SPEC [SPEC ...] : a plate of kitten clips in four colours (owner 2026-12-24: "i have pink green white black loaded", then "Not pink it's in u1 instead of pink orange").  SPEC = SIZE+BODY*N, e.g. SW*3 MG*3 LO*2 (sizes S M L; bodies W white, G green, O orange = the third colour).
Labels out: 0 white, 1 black, 2 orange (or pink), 3 green.  White kittens: orange ears, nose, cheeks, heart.  Green and orange kittens: white ones.  All have black eyes and white bright spots (those little islands get white: white is in every layer anyway, so it costs no change)."""
import re, sys, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import clip as K
O = Path(__file__).resolve().parent; BODY = {"W": (0, 1, 2), "G": (3, 1, 0), "O": (2, 1, 0)}; SPOTS = [(-2.3, .1, .55), (3.2, .1, .55), (-3.25, -1.25, .3), (2.25, -1.25, .3)]
def one(n, b):
    z = np.load(O / f"plate_{n}.npz"); v, f, l = z["v"], z["f"], z["l"]; o = np.array(BODY[b], np.int8)[l]; c = v[f].mean(1)
    for sz, sy, r in SPOTS:      # island left standing in the eye: its top (x = -LEG) and its little wall
        k = (np.hypot(c[:, 2] - (K.W / 2 + sz), c[:, 1] - sy) < r + .02) & (c[:, 0] < -K.LEG + .31) & (c[:, 0] > -K.LEG - .02); o[k & (np.abs(v[f][:, :, 0] + 1.975).max(1) < .004)] = 0
    return v, f, o
V, F, L, o, todo = [], [], [], 0, [s.split("*")[0] for s in sys.argv[2:] for _ in range(int(s.split("*")[1]))]; col = int(np.ceil(np.sqrt(len(todo) * 1.6)))
for k, s in enumerate(todo):
    v, f, l = one(s[0], s[1]); v = v.copy(); v[:, :2] -= (v[:, :2].min(0) + v[:, :2].max(0)) / 2; v[:, :2] += ((k % col) * 20., -(k // col) * 28.); V.append(v); F.append(f + o); L.append(l); o += len(v)
V = np.vstack(V); F = np.vstack(F).astype(np.int32); L = np.concatenate(L); np.savez(sys.argv[1], v=V, f=F, l=L); a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
print(len(todo), "clips", np.ptp(V, 0).round(0), "mm2 per colour", {n: round(float(a[L == i].sum())) for i, n in enumerate(("white", "black", "orange", "green"))})
