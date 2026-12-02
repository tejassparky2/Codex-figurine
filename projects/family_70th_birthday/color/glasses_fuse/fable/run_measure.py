import numpy as np, sys
sys.path.insert(0, ".")
from frame_measure import measure
C = "C:/Users/tejas/Documents/figurines/projects/family_70th_birthday/color/"
R3 = "../ss/r3.npz"
which = sys.argv[1:] or ["r3", "grandpa", "grandma", "boy"]
if "r3" in which:
    measure("r3_dad", R3, R3, 1, [-24, -12, 120.5], [0, 1, 0], 24, 11, out="fm_r3_dad.png")
    measure("r3_mom", R3, R3, 1, [21, -15, 111.5], [0, 1, 0], 20, 10, out="fm_r3_mom.png")
for n, fl in (("grandpa", 1), ("grandma", 1), ("boy", 3)):
    if n not in which: continue
    z = np.load(C + f"glasses_fuse/fill_{n}.npz"); d = -z["fwd"]; p0 = z["p0"]
    for st in ("parts_prefuse", "parts_prejoin", "parts"):
        measure(f"{n}_{st}", C + f"parts_prefuse/{n}.npz", C + f"{st}/{n}.npz", fl, p0, d, 30, 16, out=f"fm_{n}_{st}.png")
