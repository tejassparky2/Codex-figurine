"""256-colour faithful preview 3MF of the head-only GLB -- for LOOKING, not printing."""
import sys, numpy as np
sys.path.insert(0, "scripts")
import mesh3mf

d = np.load("projects/wedding couple/headwork/mesh.npz")
v, f, col = d["v"], d["f"], d["col"]

fc = col[f].mean(1)
q  = np.clip(np.round(fc / 8.0), 0, 31).astype(np.int32)
code = q[:,0]*1024 + q[:,1]*32 + q[:,2]
uniq, idx = np.unique(code, return_inverse=True)
cen = np.zeros((len(uniq),3))
n = np.bincount(idx, minlength=len(uniq))
for c in range(3):
    cen[:,c] = np.bincount(idx, weights=fc[:,c], minlength=len(uniq)) / n
pal = ["#%02X%02X%02X" % tuple(int(round(x)) for x in c) for c in cen]

# Tripo returns Y-up.  Rotate Y->Z about X: (x,y,z) -> (x,-z,y).  det = +1.
R = np.array([[1,0,0],[0,0,-1],[0,1,0]], float)
assert abs(np.linalg.det(R) - 1.0) < 1e-9
vv = v @ R.T
vv = vv - vv.mean(0)
scale = 55.0 / np.ptp(vv[:,2])
vv = vv * scale
vv = vv - vv.min(0)
print("mm W x D x H: %.2f x %.2f x %.2f" % tuple(np.ptp(vv, axis=0)))

mesh3mf.write_colorgroup_3mf("projects/wedding couple/headwork/preview.3mf",
                             vv, f, idx.astype(np.int32), pal)
np.savez("projects/wedding couple/headwork/mesh_up.npz", v=vv, f=f, col=col)
print("wrote preview.3mf (%d colours)" % len(uniq))
