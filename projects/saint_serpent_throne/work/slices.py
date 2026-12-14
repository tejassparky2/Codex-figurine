import sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
z = np.load(sys.argv[1] if len(sys.argv) > 1 else "raw.npz"); V, F, rgb = z["v"], z["f"].astype(np.int64), z["rgb"]
Zs = [float(x) for x in (sys.argv[2].split(",") if len(sys.argv) > 2 else "185,165,150,135,120,105,95,85,75,60,45,32,24,16".split(","))]
fig, axs = plt.subplots(2, (len(Zs) + 1) // 2, figsize=(4 * ((len(Zs) + 1) // 2), 8))
for ax, zc in zip(axs.ravel(), Zs):
    d = V[F, 2] - zc; s = np.sign(d)
    m = (s.min(1) < 0) & (s.max(1) > 0)
    Fm = F[m]; dm = d[m]; segs = []
    for i in range(len(Fm)):
        pts = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if dm[i, a] * dm[i, b] < 0:
                t = dm[i, a] / (dm[i, a] - dm[i, b]); p = V[Fm[i, a]] + t * (V[Fm[i, b]] - V[Fm[i, a]]); pts.append(p[:2])
        if len(pts) == 2: segs.append(pts)
    ax.add_collection(LineCollection(segs, colors=rgb[m][:len(segs)] / 255.0, linewidths=1.2))
    ax.set_xlim(-72, 72); ax.set_ylim(42, -42); ax.set_aspect("equal"); ax.set_title(f"z={zc}"); ax.grid(alpha=0.3)
plt.tight_layout(); plt.savefig(sys.argv[3] if len(sys.argv) > 3 else "look/slices.png", dpi=70)
