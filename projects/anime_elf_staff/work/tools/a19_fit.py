"""A19 fit check: overlap of staff pieces A / B with the figure in place, and the insertion sweep
(A comes down from above along the staff axis, B up from below).  usage: a19_fit.py staff_a19.npz figure_a18l.npz"""
import sys, numpy as np
import manifold3d as m3
C0 = np.array([-12.70355488, -20.50539084, 90.17552636]); AX = np.array([-0.09700185, -0.13020093, 0.98673115]); AX /= np.linalg.norm(AX)


def man(V, F):
    return m3.Manifold(m3.Mesh(vert_properties=np.ascontiguousarray(V, np.float32), tri_verts=np.ascontiguousarray(F, np.uint32)))


s = np.load(sys.argv[1]); f = np.load(sys.argv[2])
FIG = man(f["v"], f["f"]); print("figure status", FIG.status(), "volume %.0f" % FIG.volume())
for nm, travel, sign in (("A", 40.0, +1), ("B", 12.0, -1)):
    P = man(s[f"{nm}_v"], s[f"{nm}_f"])
    rows = []
    for d in np.arange(0, travel + 0.01, 1.0):
        Q = P.translate(tuple(AX * d * sign))
        rows.append((d, (Q ^ FIG).volume()))
    bad = [(d, round(v, 3)) for d, v in rows if v > 0.01]
    print(f"{nm}: overlap in place {rows[0][1]:.4f} mm3; sweep {'up' if sign > 0 else 'down'} 0..{travel:.0f} mm: "
          f"{'CLEAR' if not bad else 'HITS ' + str(bad[:12])}")
