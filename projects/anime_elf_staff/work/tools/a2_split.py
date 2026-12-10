"""A2 step 1: split strong_a1 into figure (D-socket through both fists) + staff (D-keyed rod), manifold3d.
Writes a2_parts_raw.npz-like pieces for inspection: prints bodies + volumes + bboxes."""
import json, time, sys, numpy as np, manifold3d as mf
t0 = time.time()
CL = float(sys.argv[1]) if len(sys.argv) > 1 else 0.15
z = np.load("strong_a1.npz"); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64)
G = json.load(open("staff_geo.json")); m = np.array(G["m"]); d = np.array(G["d"]); nrm = np.array(G["nrm"])
A = nrm - (nrm @ d) * d; A /= np.linalg.norm(A); U = -A; B = np.cross(d, U)       # U = flat side (body side, -nrm)
ROD_R, FLAT = 2.25, 0.6; T_UP = 29.0; T_TIP = G["tip_t"]
mf.set_circular_segments(64)
def xf(man, origin_t):   # local (x=U, y=B, z=d) -> world, origin at axis point t
    o = m + origin_t * d; M = np.c_[U, B, d, o]; return man.transform(M)
def dprism(r, flat_at, t_lo, t_hi):
    cyl = mf.Manifold.cylinder(t_hi - t_lo, r, r, 96)
    box = mf.Manifold.cube((2 * r + 4, 2 * r + 4, t_hi - t_lo + 2)).translate((flat_at, -r - 2, -1))
    return xf(cyl - box, t_lo)
def cyl(r, t_lo, t_hi):
    return xf(mf.Manifold.cylinder(t_hi - t_lo, r, r, 96), t_lo)
model = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32), face_id=np.arange(len(F), dtype=np.uint32)))
print("model", model.status(), "vol %.0f" % model.volume())
sock = dprism(ROD_R + CL, ROD_R - FLAT + CL, -75, 75)
cut = mf.Manifold.batch_boolean([sock, cyl(3.0, T_UP - 0.2, 95), cyl(3.6, -75, -44.0)], mf.OpType.Add)
fig = model - cut
bod = sorted(fig.decompose(), key=lambda b: -b.volume())
print("figure bodies", len(bod))
for b in bod[:12]:
    bb = np.array(b.bounding_box()).reshape(2, 3) if len(b.bounding_box()) == 6 else b.bounding_box()
    print("  vol %9.2f bbox %s" % (b.volume(), np.round(np.array(bb, float).ravel(), 1)))
top = model ^ cyl(25, T_UP, 95) if hasattr(model, "__xor__") else None
top = mf.Manifold.batch_boolean([model, cyl(25, T_UP, 95)], mf.OpType.Intersect)
tb = sorted(top.decompose(), key=lambda b: -b.volume())
print("top region bodies", len(tb))
for b in tb[:8]:
    print("  vol %9.2f bbox %s" % (b.volume(), np.round(np.array(b.bounding_box(), float).ravel(), 1)))
print("%.0f s" % (time.time() - t0))
