import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
z = np.load("wrist.npz"); ts = [-1.5, -0.75, 0.0, 0.75, 1.5, 2.25]
fig, ax = plt.subplots(2, 3, figsize=(12, 8))
for a, t in zip(ax.ravel(), ts):
    s = z[f"s{t:+.2f}"]; a.add_collection(LineCollection(s[:, :, ::-1], lw=0.8)); a.set_xlim(-5, 5); a.set_ylim(-5, 5); a.set_aspect(1); a.grid(alpha=.3)
    a.set_title(f"t {t:+.2f} mm (x = w, y = u up)"); a.plot(0, 0, "r+")
plt.tight_layout(); plt.savefig("sections.png", dpi=80)
