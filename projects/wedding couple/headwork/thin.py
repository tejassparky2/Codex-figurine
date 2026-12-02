"""Thinnest free-standing features at print scale, so nothing snaps off."""
import sys, numpy as np
sys.path.insert(0,"scripts")
d = np.load("projects/wedding couple/headwork/mesh_up.npz")
v, f = d["v"], d["f"]
for H in (100.0, 120.0, 140.0):
    s = H / np.ptp(v[:,2]); vs = v*s
    z = vs[:,2]; top = z.max()
    # kalgi plume: everything above the turban crown
    pl = vs[z > top - 0.08*H]
    print("H=%3.0f mm | kalgi plume (top 8%%): %.2f x %.2f x %.2f mm"
          % (H, *np.ptp(pl, axis=0)))
    # slab-wise minimum horizontal thickness of the plume
    mins = []
    for zz in np.linspace(top-0.08*H, top-0.005*H, 12):
        sl = vs[np.abs(z-zz) < 0.004*H]
        if len(sl) > 20: mins.append(min(np.ptp(sl[:,0]), np.ptp(sl[:,1])))
    if mins: print("        thinnest plume slab: %.2f mm" % min(mins))
