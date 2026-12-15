"""r7: collision table for one part at one orientation: height bands where more than 4 colours are present (0.2 mm
bands, 0.3 mm margin as pause_plan.band_counts), and per colour the mm2 of faces inside the band + where (x,y,z
bbox in the part frame).  usage: r7_collide.py PART.npz TURN TILT [--hide MASK.npy]"""
import sys, json
import numpy as np
sys.path[:0] = ["../../../../scripts"]
import pause_plan as pp, pal, meshops
z = np.load(sys.argv[1]); turn, tilt = float(sys.argv[2]), float(sys.argv[3])
F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); V0 = np.asarray(z["v"], float)
keep = ~z["cap"].astype(bool)
if "--hide" in sys.argv: keep &= ~np.load(sys.argv[sys.argv.index("--hide") + 1])
c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
V = pp.tilt(V0 @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]), tilt)
r, lo, hi = pp.slot_ranges(V, F[keep], L[keep])
slots, present = pp.band_counts(lo, hi, L[keep], 0.2, 0.3, float(V[:, 2].max()))
cnt = present.sum(1); over = cnt > 4
# contiguous bands
bands = []; i = 0
while i < len(over):
    if over[i]:
        j = i
        while j + 1 < len(over) and over[j + 1]: j += 1
        bands.append((i * 0.2, (j + 1) * 0.2)); i = j + 1
    else: i += 1
fz = V[F][:, :, 2]; zlo, zhi = fz.min(1), fz.max(1); ar = meshops.face_areas(V0, F); cc = V0[F].mean(1)
import os
SEEN = np.load(sys.argv[1].replace('.npz', '_seen.npy')) if os.path.exists(sys.argv[1].replace('.npz', '_seen.npy')) else np.ones(len(F))
rep = {"turn": turn, "tilt": tilt, "bands": []}
for a, b in bands:
    row = {"band_mm": [round(a, 1), round(b, 1)], "colours": {}}
    inb = keep & (zhi >= a - 0.3) & (zlo <= b + 0.3)
    for k in np.unique(L[inb]):
        m = inb & (L == k)
        row["colours"][pal.NAMES[k]] = {"mm2": round(float(ar[m].sum()), 1), "visible_mm2": round(float(ar[m & (SEEN > 0)].sum()), 2), "bbox_part": [np.round(cc[m].min(0), 1).tolist(), np.round(cc[m].max(0), 1).tolist()]}
    rep["bands"].append(row)
print(json.dumps(rep, indent=0)[:6000])
