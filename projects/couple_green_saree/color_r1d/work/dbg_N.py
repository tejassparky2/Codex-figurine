import sys, numpy as np, os
sys.path.insert(0, os.getcwd())
sys.argv = ["x", "../color_r1c/work/final/groom.npz", "work/_dbg.npz"]
src = open("g0_refill.py").read().split("# 3. result")[0].replace("os.path.dirname(os.path.abspath(__file__))", "os.getcwd()")
exec(src)
import rv
tiles = []
for nm, fl in (("fld", fld), ("fld_F1", np.minimum(fld, F1)), ("fld_F2", np.minimum(fld, F2)), ("occ", ndi.gaussian_filter(occ.astype(np.float32), 0.6))):
    vv, fN, _, _ = measure.marching_cubes(fl, 0.5, spacing=(VX, VX, VX)); vv = vv + org0 + [0, 0, 1.0]
    lk = rv.Look(vv, fN, np.zeros(len(fN), np.int16))
    tiles += r1d.face_shots(lk, "groom", [(-60, 0), (60, 0)], half=6, W=400, ab=(0, 0), modes=("grey",), tag=nm + " ")
rv.grid(tiles, 4).save("work/dbg_N.png")
