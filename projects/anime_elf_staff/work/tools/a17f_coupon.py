"""A17f/A17g fit coupon, REVERSED KEY as on the model: a 1.25 x 1.3 x 1.15 deep SLOT in block 2 (figure side) and a
1.15 x 1.0 x 1.0 TAB on the stub disc (staff side), clearances 0.15 sides / 0.15 bottom / 0.2 end. Otherwise as the A17d fit coupon (same 4.0 mm rod, 4.3 mm socket, key tab + 0.15 notch as the A17d ring; copy of a2c_coupon). A2c fit coupon (old coupons void): 4 ROUND socket channels (clearance 0.10/0.15/0.20/0.25 radial = 4.20/4.30/4.40/
4.50 mm, notches 1-4) leaning as the real socket at -45, plus a 33 mm ROUND rod stub (4.0 mm) lying as the staff prints
(axis height from staff_print_a2c.json; end block = handle) and a key test: a 1.0 x 1.0 x 1.2 tab on block 2 and a
collar disc with the +0.15 notch on the stub end.  Single colour.  -> coupon_a17f.3mf + .npz"""
import json, sys, numpy as np, manifold3d as mf
sys.path.insert(0, "../../../scripts"); import mesh3mf, pause_plan as PP
G = json.load(open("a2c_frame.json")); d, U = np.array(G["d"]), np.array(G["U"])
def Rx(v):
    T = PP.tilt(np.array([[0, 0, 0], v], float), -45.0); return T[1] - T[0]
dt, Ut = Rx(d), Rx(U); Ut -= (Ut @ dt) * dt; Ut /= np.linalg.norm(Ut); Bt = np.cross(dt, Ut)
print("socket axis at -45: %.1f deg from vertical" % np.degrees(np.arccos(abs(dt[2]))))
R = G["rod_r"]; mf.set_circular_segments(96)
blocks = []
for i, cl in enumerate((0.10, 0.15, 0.20, 0.25)):
    cx = i * 12.0
    box = mf.Manifold.cube((12.02, 11.0, 10.0)).translate((cx - 6.01, -5.5, 0))
    ch = mf.Manifold.cylinder(40, R + cl, R + cl, 96).translate((0, 0, -20)).transform(np.c_[Ut, Bt, dt, [cx, 0, 5.0]])
    blk = box - ch
    for k in range(i + 1):
        blk = blk - mf.Manifold.cube((0.8, 1.2, 1.2)).translate((cx - 4.5 + k * 1.6, -5.5 - 0.6, 10.0 - 0.6))
    blocks.append(blk)
# key tab test on the top of block 2 (clearance 0.15 channel), beside the channel mouth: 1.0 x 1.0 x 1.2
slot = mf.Manifold.cube((1.25, 1.3, 1.15 + 0.5)).translate((12.0 + 3.6, 3.2, 10.0 - 1.15))   # A17f slot (figure landing)
coupon = mf.Manifold.batch_boolean(blocks, mf.OpType.Add) - slot
H = json.load(open("staff_print_a2c.json"))["rod_axis_z"]
rod = mf.Manifold.cylinder(33.0, R, R, 96).transform(np.c_[[0, 0, -1.0], [0, 1.0, 0], [1.0, 0, 0], [0, 0, 0]]).translate((0, 0, H))
blockh = mf.Manifold.cube((3.0, 2 * R, H)).translate((30.0, -R, 0))
# collar disc (r collar) with the +0.15 notch on its face, standing on the plate at the stub's far end
NT = G["notch"]; RC = G["collar_r"]
disc = mf.Manifold.cylinder(3.0, RC, RC, 96)
ktab = mf.Manifold.cube((1.15, 1.0, 1.0 + 0.01)).translate((1.9, -0.5, 3.0 - 0.01))   # A17f staff key tab, 1.0 mm engaged
disc = (disc + ktab).translate((-RC - 3.0, 0, 0))
stub = (rod + blockh + disc).translate((0, 18.0, 0))
for nm, man in (("coupon block", coupon), ("rod stub + tab disc", stub)):
    print(nm, "bodies", len(man.decompose()), "vol %.0f mm3" % man.volume(), "bbox", np.round(man.bounding_box(), 2), man.status())
def arr(man):
    mg = man.to_mesh(); return np.asarray(mg.vert_properties)[:, :3].astype(float), np.asarray(mg.tri_verts).astype(np.int64)
(Vc, Fc), (Vs, Fs) = arr(coupon), arr(stub)
np.savez("coupon_a17f.npz", v_block=Vc.astype(np.float32), f_block=Fc.astype(np.int32), v_stub=Vs.astype(np.float32), f_stub=Fs.astype(np.int32))
mesh3mf.write_bambu_project("coupon_a17f.3mf", [(Vc, Fc, None), (Vs, Fs, None)], ["#FFFFFF"], name="coupon_a17f")
print("wrote coupon_a17f.3mf + coupon_a17f.npz")
