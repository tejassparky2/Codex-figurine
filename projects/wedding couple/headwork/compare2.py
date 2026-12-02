"""Normalise both models by the groom's turban width, then compare mesh density
on the head itself.  Turban width is the one feature present and unambiguous in
both, so it is the honest common ruler."""
import numpy as np

def turban_width(v):
    z = v[:,2]; hi = z.max() - 0.15*np.ptp(z)
    t = v[z >= hi]
    return np.ptp(t[:,0]), np.ptp(t[:,1])

def head_density(v, f, name):
    wx, wy = turban_width(v)
    ruler = max(wx, wy)
    s = 40.0 / ruler                       # put the turban at 40 mm across
    vs = v * s
    z = vs[:,2]; top = z.max()
    tri = vs[f]; cz = tri[:,:,2].mean(1)
    m = cz > top - 60.0                    # the head block, 60 mm down from the crown
    a = 0.5*np.linalg.norm(np.cross(tri[m,1]-tri[m,0], tri[m,2]-tri[m,0]), axis=1)
    print("%-20s turban ruler %.4f  ->  head faces %7d   mean tri %.4f mm2   edge ~%.3f mm"
          % (name, ruler, m.sum(), a.mean(), np.sqrt(4*a.mean()/np.sqrt(3))))
    return m.sum()

d = np.load("projects/wedding couple/work/mesh.npz")
full = head_density(d["v"], d["f"], "full couple")
d2 = np.load("projects/wedding couple/headwork/mesh_up.npz")
head = head_density(d2["v"], d2["f"], "heads bust")
print("\nhead-only carries %.1fx the triangles on the same-sized head" % (head/full))
