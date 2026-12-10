import json, numpy as np, manifold3d as mf
def load(p):
    z = np.load(p); return mf.Manifold(mf.Mesh(vert_properties=z["v"].astype(np.float32), tri_verts=z["f"].astype(np.uint32)))
fg, st = load("figure_a2.npz"), load("staff_a2.npz")
G = json.load(open("a2_frame.json")); m, d = np.array(G["m"]), np.array(G["d"])
x = mf.Manifold.batch_boolean([fg, st], mf.OpType.Intersect)
for b in sorted(x.decompose(), key=lambda b: -b.volume())[:8]:
    bb = np.array(b.bounding_box()); c = (bb[:3] + bb[3:]) / 2
    print("overlap %.3f mm3 bbox %s  t %.1f" % (b.volume(), bb.round(1), (c - m) @ d))
