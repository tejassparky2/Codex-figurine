"""r1c whole-part edge polish (owner 2026-12-08: "see pixel by pixel every edges"): csmooth (couple r7, LESSONS C5:
Gaussian smoothing of each boundary chain along its arc length, then a conforming cut along the smoothed curve) on
EVERY two-colour boundary of the part, pair by pair, chains >= MIN_LEN mm.  Designed (protected) faces and caps never
change, so the designed eyes, lash, brows, bindi, sindoor, nath and the glasses fill keep their edges.
The 1-2 triangle sawtooth that object_score measures as wiggle (r1b: 0.25 rad/mm on 2,000 mm of boundary per part)
becomes a smooth curve within ~0.1 mm of the old edge, so a crease-traced edge stays on its crease.
Then pieces < SPECK mm2 that the cuts made merge into their neighbour.
usage: c5_polish.py in.npz in_protect.npy out.npz out_protect.npy [sigma=0.3] [pairs a-b,a-b]"""
import sys, json, time
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import c4_spot as S
import r6, csmooth

MIN_LEN = 1.0
SPECK = 0.05
a = sys.argv
d = S.load(a[1], a[2])
sigma = float(a[5]) if len(a) > 5 else 0.3
L = d["l"]
if len(a) > 6:
    pairs = [tuple(int(x) for x in p.split("-")) for p in a[6].split(",")]
else:
    fa, fb = r6.adjacency(d["f"])
    m = L[fa] != L[fb]
    pp = np.unique(np.sort(np.stack([L[fa][m], L[fb][m]], 1), 1), axis=0)
    pairs = [tuple(int(x) for x in p) for p in pp]
t0 = time.time(); rep = {"sigma": sigma, "pairs": {}}
n0 = len(d["f"])
for (x, y) in pairs:
    t = time.time()
    may = ~d["protect"] & ~d["cap"]
    d, info = csmooth.smooth_line(d, may, x, y, sigma=sigma, band=0.45, min_len=MIN_LEN, speck=SPECK, name=f"{x}-{y}",
                                  artefact=SPECK)
    ch = info.get("chains", [])
    rep["pairs"][f"{x}-{y}"] = {"chains": len(ch) if isinstance(ch, list) else ch,
                                "max_dev": max([c["max_dev"] for c in ch], default=0) if isinstance(ch, list) else None,
                                "to_a_mm2": info.get("to_a_mm2"), "to_b_mm2": info.get("to_b_mm2"),
                                "faces_added": info.get("faces_added"), "s": round(time.time() - t, 1)}
    print(f"pair {x}-{y}: {rep['pairs'][f'{x}-{y}']}", flush=True)
S.save(a[3], a[4], d)
oe, nm = r6.edge_stats(d["f"])
rep["_mesh"] = {"faces_in": n0, "faces_out": len(d["f"]), "open_edges": oe, "nonmanifold": nm,
                "seconds": round(time.time() - t0, 1)}
json.dump(rep, open(a[3] + ".json", "w"), indent=1)
print(json.dumps(rep["_mesh"]))
