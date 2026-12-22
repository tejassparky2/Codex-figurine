import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv, job
V, F, L0 = job.base()
L = np.load(sys.argv[1]); out = sys.argv[2]
lk = rv.Look(V, F, L)
rv.turnaround(lk, yaws=(0, 45, 90, 135, 180, 225, 270, 315), W=420, Hh=880).save(out)
