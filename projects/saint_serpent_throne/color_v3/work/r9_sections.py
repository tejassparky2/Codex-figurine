"""r9: cross-sections x = const through the loop zone, r7 | r8 | r9 (saint orange, part 1 blue, glue faces dashed).
usage: r9_sections.py OUT.png x1,x2,..  TAG:SAINT:PART1 ..."""
import sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
def section(V, F, x0):
    P = V[F]; d = P[:, :, 0] - x0; m = (d.min(1) < 0) & (d.max(1) > 0); P = P[m]; d = d[m]; segs = np.zeros((len(P), 2, 2)); n = np.zeros(len(P), int)
    for a, b in ((0, 1), (1, 2), (2, 0)):
        cr = (d[:, a] * d[:, b]) < 0; t = d[cr, a] / (d[cr, a] - d[cr, b]); pt = P[cr, a] + t[:, None] * (P[cr, b] - P[cr, a])
        idx = np.flatnonzero(cr); segs[idx, np.minimum(n[idx], 1)] = pt[:, 1:]; n[idx] += 1
    return segs[n >= 2], np.flatnonzero(m)[n >= 2]
out = sys.argv[1]; XS = [float(t) for t in sys.argv[2].split(",")]; sets = [a.split(":") for a in sys.argv[3:]]
fig, ax = plt.subplots(len(sets), len(XS), figsize=(5.2 * len(XS), 4.6 * len(sets)), squeeze=False)
for r, (tag, sp, pp) in enumerate(sets):
    Z = [np.load(sp), np.load(pp)]
    for q, x0 in enumerate(XS):
        a = ax[r, q]
        for z, col in zip(Z, ("#f08000", "#2060c0")):
            V = z["v"].astype(float); F = z["f"].astype(np.int64); cap = z["cap"].astype(bool)
            if "newcap" in z.files: cap = cap | z["newcap"].astype(bool)
            s, fi = section(V, F, x0)
            a.add_collection(LineCollection(s[~cap[fi]], colors=col, linewidths=0.9))
            if col == "#2060c0": a.add_collection(LineCollection(s[cap[fi]], colors="k", linewidths=1.3, linestyles="dashed"))
        a.set_xlim(-6, 16); a.set_ylim(54, 71) if x0 > 0 else a.set_ylim(45, 70); a.set_aspect("equal"); a.grid(alpha=0.3)
        a.set_title(f"{tag}  x = {x0:g} mm  (y back ->, z up)", fontsize=10)
fig.suptitle("saint orange, part 1 blue, glue joint dashed black", fontsize=11); fig.tight_layout(); fig.savefig(out, dpi=110)
