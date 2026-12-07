import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from pathlib import Path
P = Path(__file__).resolve().parents[1] / "color" / "parts"
W = np.load("wrist.npz"); c, n, u, w = W["c"], W["n"], W["u"], W["w"]
fig, ax = plt.subplots(figsize=(7, 7))
for nm, col in [("grandpa", "c"), ("grandma", "y"), ("dad", "g"), ("girl", "m"), ("mom", "r"), ("boy", "b")]:
    z = np.load(P / f"{nm}.npz"); V = z["v"].astype(float)
    d = V - c; t = d @ n; pu = d @ u; pw = d @ w
    m = (t > -2.2) & (t < 1.2) & (np.hypot(pu, pw) < 12)
    if m.any(): ax.plot(pw[m], pu[m], ".", ms=1, color=col, label=f"{nm} {m.sum()}")
ax.set_aspect(1); ax.grid(alpha=.3); ax.legend(); ax.set_xlabel("w (+ = toward +y, back)"); ax.set_ylabel("u (up)")
ax.set_title("all geometry within the band slab t -2.2..+1.2 mm")
plt.savefig("free_dirs.png", dpi=80)
print("world dirs: u", np.round(u, 2), "w", np.round(w, 2), "n", np.round(n, 2))
