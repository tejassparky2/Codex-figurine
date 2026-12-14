import sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
z = np.load("raw.npz"); V, F, rgb = z["v"], z["f"].astype(np.int64), z["rgb"]
def sec(ax, axis, val, xl, zl, other):
    d = V[F, axis] - val; s = np.sign(d); m = (s.min(1) < 0) & (s.max(1) > 0); Fm = F[m]; dm = d[m]; segs = []; cols = []
    for i in range(len(Fm)):
        pts = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if dm[i, a] * dm[i, b] < 0:
                t = dm[i, a] / (dm[i, a] - dm[i, b]); p = V[Fm[i, a]] + t * (V[Fm[i, b]] - V[Fm[i, a]]); pts.append(p[[other, 2]])
        if len(pts) == 2: segs.append(pts); cols.append(rgb[m][i] / 255)
    ax.add_collection(LineCollection(segs, colors=cols, linewidths=1.3)); ax.set_xlim(*xl); ax.set_ylim(*zl); ax.set_aspect("equal"); ax.grid(alpha=.3)
    ax.set_title(f"{'xyz'[axis]}={val}")
fig, axs = plt.subplots(1, 6, figsize=(30, 8))
sec(axs[0], 0, -37.5, (-10, 30), (30, 65), 1)
sec(axs[1], 1, 12.5, (-50, -25), (30, 65), 0)
sec(axs[2], 0, 0.0, (-30, 30), (0, 150), 1)
sec(axs[3], 0, -20.0, (-30, 30), (0, 150), 1)
sec(axs[4], 0, 20.0, (-30, 30), (0, 150), 1)
sec(axs[5], 0, 40.0, (-30, 30), (0, 150), 1)
plt.tight_layout(); plt.savefig("look/vsec.png", dpi=60)
