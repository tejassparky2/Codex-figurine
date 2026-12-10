"""Fit coupon: 4 D-socket channels (clearance 0.10/0.15/0.20/0.25, notches 1-4) oriented as the real socket at -45,
plus a 30 mm D-rod stub that prints raised on its flat like the staff (3.98 mm, end block = handle).  Single colour."""
import json, sys, numpy as np, manifold3d as mf
sys.path.insert(0, "../../../scripts"); import mesh3mf, pause_plan as PP
G = json.load(open("a2b_frame.json")); d, U = np.array(G["d"]), np.array(G["U"])
def Rx(v):
    T = PP.tilt(np.array([[0, 0, 0], v], float), -45.0); return T[1] - T[0]
dt, Ut = Rx(d), Rx(U); Ut -= (Ut @ dt) * dt; Ut /= np.linalg.norm(Ut); Bt = np.cross(dt, Ut)
print("socket axis at -45: %.1f deg from vertical (%.1f deg above the plate)" % (np.degrees(np.arccos(abs(dt[2]))), 90 - np.degrees(np.arccos(abs(dt[2])))))
R, FL = G["rod_r"], G["rod_r"] - G["flat"]
mf.set_circular_segments(96)
def dprism(r, fa, L):
    c = mf.Manifold.cylinder(L, r, r, 96).translate((0, 0, -L / 2))
    return c - mf.Manifold.cube((2 * r + 4, 2 * r + 4, L + 2)).translate((fa, -r - 2, -L / 2 - 1))
blocks = []
for i, cl in enumerate((0.10, 0.15, 0.20, 0.25)):
    cx = i * 12.0
    box = mf.Manifold.cube((12.02, 11.0, 10.0)).translate((cx - 6.01, -5.5, 0))
    ch = dprism(R + cl, FL + cl, 40).transform(np.c_[Ut, Bt, dt, [cx, 0, 5.0]])
    blk = box - ch
    for k in range(i + 1):                     # notches on the top front edge: 1..4
        blk = blk - mf.Manifold.cube((0.8, 1.2, 1.2)).translate((cx - 4.5 + k * 1.6, -5.5 - 0.6, 10.0 - 0.6))
    blocks.append(blk)
coupon = mf.Manifold.batch_boolean(blocks, mf.OpType.Add)
# rod stub: along X, flat DOWN at z = 3.98 (as the staff), 33 mm; end block under the last 3 mm (handle)
H = json.load(open("staff_print_a2b.json"))["flat_height"]
rod = dprism(R, FL, 33.0).transform(np.c_[[0, 0, -1.0], [0, 1.0, 0], [1.0, 0, 0], [16.5, 0, 0]])   # local x(U) -> -Z
rod = rod.translate((0, 0, H + FL))           # flat (local x = FL -> z = -FL) lands at z = H
blockh = mf.Manifold.cube((3.0, 2 * R, H + FL)).translate((30.0, -R, 0))
stub = (rod + blockh).translate((0, 18.0, 0))
for nm, man in (("coupon block", coupon), ("rod stub", stub)):
    print(nm, "bodies", len(man.decompose()), "vol %.0f mm3" % man.volume(), "bbox", np.round(man.bounding_box(), 2), man.status())
def arr(man):
    mg = man.to_mesh(); return np.asarray(mg.vert_properties)[:, :3].astype(float), np.asarray(mg.tri_verts).astype(np.int64)
(Vc, Fc), (Vs, Fs) = arr(coupon), arr(stub)
np.savez("fit_coupon_a2b.npz", v_block=Vc.astype(np.float32), f_block=Fc.astype(np.int32), v_stub=Vs.astype(np.float32), f_stub=Fs.astype(np.int32))
mesh3mf.write_bambu_project("fit_coupon_a2b.3mf", [(Vc, Fc, None), (Vs, Fs, None)], ["#FFFFFF"], name="fit_coupon")
print("wrote fit_coupon.3mf + fit_coupon_a2b.npz")
