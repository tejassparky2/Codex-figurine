"""color_r1 P1 ablations: which designed features make the pause plan impossible.  Base = work/plan_labels.npz with
the boy's lips -> skin (C4) and his watch dial -> orange (owner: watch orange).  Variants drop or merge one feature.
usage: plan_ablate.py variant[,variant] [tilts]  -> prints the turn x tilt stop grid per variant"""
import sys, json
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, job
import pause_plan as pp

z = np.load(job.H / "work/plan_labels.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L0 = z["l"].astype(int)
c = V[F].mean(1); x, y, zz = c.T
boyface = (x > 15) & (x < 42) & (y < -18) & (zz > 116) & (zz < 136)
L0[boyface & (L0 == job.ORANGE)] = job.SKIN                          # lips skin (RULES 4.3)
bwatch = np.linalg.norm(c - [1.0, -18.0, 70.0], axis=1) < 6.5
L0[bwatch & (L0 == job.WHITE)] = job.ORANGE                          # boy watch all orange
teeth = (x > 18) & (x < 34) & (zz > 121) & (zz < 131) & (y < -26) & (L0 == job.WHITE)
dwatch = (x > -50) & (x < -30) & (zz > 66) & (zz < 90) & (L0 == job.BLACK)
print("teeth faces", teeth.sum(), "dad watch black faces", dwatch.sum(), flush=True)
np.savez_compressed(job.H / "work/plan_labels2.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=L0.astype(np.int8))
VAR = {"base": {}, "teeth_skin": {"teeth": job.SKIN}, "watch_blue": {"dwatch": job.BLUE},
       "watch_blue+teeth_skin": {"teeth": job.SKIN, "dwatch": job.BLUE}, "watch_white": {"dwatch": job.WHITE},
       "watch_orange": {"dwatch": job.ORANGE}}
TILTS = [int(t) for t in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0, -15, -30, -45]
out = {}
for vn in sys.argv[1].split(","):
    L = L0.copy()
    for k, col in VAR[vn].items():
        L[{"teeth": teeth, "dwatch": dwatch}[k]] = col
    grid = {}
    for yaw in range(-90, 91, 15):
        cz, sz = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        Vy = V @ np.array([[cz, sz, 0], [-sz, cz, 0], [0, 0, 1]])
        row = []
        for tilt in TILTS:
            r, _, _ = pp.slot_ranges(pp.tilt(Vy, tilt), F, L)
            pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=20000)
            s = None if pl is None else pp.count_stops(pl)[0]
            grid[f"{yaw},{tilt}"] = s; row.append(f"{tilt:+d}:{'-' if s is None else s}")
        print(f"{vn:22s} turn {yaw:+4d}: " + "  ".join(row), flush=True)
    out[vn] = grid
json.dump(out, open(job.H / f"plan_ablate_{sys.argv[1].replace(',', '_')}.json", "w"), indent=1)
