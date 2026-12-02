import sys, numpy as np
sys.path.insert(0, "scripts")
d = np.load("projects/wedding couple/headwork/mesh_up.npz")
v, f = d["v"], d["f"]
tri = v[f]
n = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
a = np.linalg.norm(n, axis=1) * 0.5
nz = n[:,2] / np.maximum(np.linalg.norm(n,axis=1), 1e-12)
cz = tri[:,:,2].mean(1)
tot = a.sum()
print("total area %.1f mm2   Z range %.2f .. %.2f" % (tot, v[:,2].min(), v[:,2].max()))
down = nz < -0.95
print("down-facing (nz<-0.95): %.1f mm2 = %.1f%%" % (a[down].sum(), 100*a[down].sum()/tot))
for lo in (0.0, 0.5, 1.0, 2.0, 3.0):
    m = down & (cz < lo + 0.5)
    print("   of which below z=%.1f mm: %.1f mm2" % (lo+0.5, a[m].sum()))
# how flat is the bottom 1 mm
low = v[v[:,2] < 1.0]
print("verts below z=1.0: %d" % len(low))
# overhang audit: faces steeper than 45 deg downward
ov = (nz < -0.7071) & (cz > 2.0)
print("overhang faces (>45deg down, above 2mm): %.1f mm2 = %.1f%%" % (a[ov].sum(), 100*a[ov].sum()/tot))
