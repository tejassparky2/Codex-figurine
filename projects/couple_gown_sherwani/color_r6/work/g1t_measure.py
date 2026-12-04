"""G1t: the gate's strand on his right sideburn (a+0): its faces (acspot), their normals vs the a+0 camera, and the
black band's width seen face-on (along the strand faces' mean normal) vs seen from the front (a+0 = snapview yaw 0).
usage: g1t_measure.py groom.npz"""
import sys; sys.path.insert(0, ".")
import numpy as np
from scipy import ndimage as ndi
import acspot, hmap, r6

z, sc = acspot.scene(sys.argv[1])
p = (15.02, -2.39, 100.08)
found, _ = acspot.spot(sc, p, [0], 1.0, ("strand",))
f = [x for x in found if x["kind"] == "strand"][0]
fid = f["faces"]; fid = fid[sc.L[fid] == 1]
n = sc.nrm[fid].astype(float); nm = n.mean(0); nm /= np.linalg.norm(nm)
cam_f = np.asarray(f["cam"].f, float)
print(f"strand {f['area_mm2']} mm2 in view, {len(fid)} black faces; |cos| to the a+0 camera: median "
      f"{np.median(np.abs(n @ cam_f)):.2f}, of the mean normal {abs(nm @ cam_f):.2f} "
      f"(angle {np.degrees(np.arccos(abs(nm @ cam_f))):.0f} deg)")
V, F, L = z["v"], z["f"], z["l"]
c = sc.cen[fid].mean(0)
sel = r6.ball(V, F, c, 4.0)
for name, vd in (("face-on", nm), ("front a+0", -cam_f)):
    pr = hmap.Proj(V, F, c, vd, [0, 0, 1], 2.0, 120, sel)
    ok = pr.ids >= 0; lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
    blk = lab == 1
    dt = ndi.distance_transform_edt(blk) / 120
    px, py, _ = pr.pix(sc.cen[fid].astype(float))
    px = np.clip(np.round(px).astype(int), 0, pr.W - 1); py = np.clip(np.round(py).astype(int), 0, pr.W - 1)
    w = 2 * dt[py, px]
    # band width along the strand: the ridge of the distance map near the strand pixels
    ridge = ndi.maximum_filter(dt, 15)[py, px] * 2
    print(f"  {name}: band width at the strand faces: median {np.median(ridge):.2f} mm, min {ridge.min():.2f}, "
          f"max {ridge.max():.2f}")
