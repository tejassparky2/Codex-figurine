"""color_r1b b6: before (final_r1) | after (final_r1b) zooms at 80 px/mm: both eyes, both brows, moustache, at the face
yaw and the bust front.  out: renders/r1b_before_after.png"""
import sys
from pathlib import Path
HB = Path(__file__).resolve().parent
sys.path.insert(0, str(HB.parent / "color_r1"))
import numpy as np, job  # noqa: E402
sys.path.insert(0, str(job.H / "tools"))
import rv  # noqa: E402
h = job.head(); o, U, R = h["origin"], h["up"], h["right"]; FY = h["yaw"]
mo = h["mouth"]; pm = 0.5 * (np.asarray(mo["left"]) + np.asarray(mo["right"])) + U * 1.5
shots = [("eyes face yaw", o + U * 0.3, 5.5, FY), ("eyes bust front", o + U * 0.3, 5.5, 0.0),
         ("brows face yaw", o + U * 3.2, 5.5, FY), ("moustache face yaw", pm, 5.5, FY), ("moustache bust front", pm, 5.5, 0.0)]
cols = []
for tag, path in (("r1 before", job.H / "final_r1.npz"), ("r1b after", HB / "final_r1b.npz")):
    z = np.load(path); lk = rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16))
    cols.append([rv.label(lk.shot(p, hh, y, 0, 1760, mode="lit", Hh=880, ss=2)[0], f"{tag}: {nm}") for nm, p, hh, y in shots])
tiles = [t for pair in zip(*cols) for t in pair]
rv.grid(tiles, 2).save(HB / "renders/r1b_before_after.png")
print("ok")
