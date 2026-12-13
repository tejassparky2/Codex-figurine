"""krishna color_r1 s2 (rough object split for the P1 plan; refined by s3_gold.py):
  Y (yellow+gold texture) -> gold above the dhoti top (ZD mm) except the BACK PANEL (smooth garment Tripo sculpted on
  the back between the shoulders and the waistband; texture yellow with green trim; the art shows no back):
  PANEL = green (stole cloth, default) | yellow (texture) | skin  (python s2_objects.py [green|yellow|skin])
out: work/labels_s2_<panel>.npy, work/panel_mask.npy"""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, job, meshops
ZD = 44.0
z = job.load("base.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64)
L = np.load(job.W / "labels_s1.npy").astype(np.int8)
nrm, A = meshops.face_normals_areas(V, F); c = V[F].mean(1)
Y = L == job.YELLOW
panel = Y & (c[:, 1] > 2) & (c[:, 2] >= 33) & (c[:, 2] < 86) & (np.abs(c[:, 0]) < 23) & (nrm[:, 1] > -0.2)
np.save(job.W / "panel_mask.npy", panel)
mode = sys.argv[1] if len(sys.argv) > 1 else "green"
out = L.copy()
out[Y & (c[:, 2] > ZD) & ~panel] = job.GOLD
out[panel] = {"green": job.GREEN, "yellow": job.YELLOW, "skin": job.SKIN}[mode]
np.save(job.W / f"labels_s2_{mode}.npy", out)
print(mode, "panel mm2 %.0f" % A[panel].sum(), {job.NAMES[k]: round(float(A[out == k].sum())) for k in range(6)})
