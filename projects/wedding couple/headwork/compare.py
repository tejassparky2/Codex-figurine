import sys, numpy as np
sys.path.insert(0,"scripts")

def stats(v, f, label, head_band):
    tri = v[f]
    a = 0.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0]), axis=1)
    cz = tri[:,:,2].mean(1)
    zmin, zmax = v[:,2].min(), v[:,2].max()
    lo = zmin + head_band[0]*(zmax-zmin); hi = zmin + head_band[1]*(zmax-zmin)
    m = (cz>=lo) & (cz<=hi)
    edge = np.sqrt(4*a[m].mean()/np.sqrt(3))     # equilateral-equivalent edge
    print("%-22s H=%6.2f mm  faces=%8d   head band %5.1f-%5.1f mm: %7d faces, "
          "mean tri %.4f mm2, edge ~%.3f mm"
          % (label, zmax-zmin, len(f), lo, hi, m.sum(), a[m].mean(), edge))

d = np.load("projects/wedding couple/work/mesh.npz")
v, f = d["v"], d["f"]
stats(v, f, "full couple @140mm", (0.72, 1.00))

d2 = np.load("projects/wedding couple/headwork/mesh_up.npz")
v2, f2 = d2["v"], d2["f"]
for H in (100.0, 120.0):
    vs = v2 * (H / np.ptp(v2[:,2]))
    stats(vs, f2, "heads bust @%dmm" % H, (0.40, 1.00))
