"""A2 build: staff SEPARATE with a D-keyed 4.5 mm rod; figure with D-sockets through both fists.
strong_a1.npz -> figure_a2.npz + staff_a2.npz (v f l rgb parent kind).  python a2_build.py [clearance=0.15]
Frame: d = staff axis (staff_geo.json), U = flat side = -crescent normal (body side, so the crescent faces front and
lies flat when the staff lies on the flat), B = d x U.  kind: 0 Tripo, 1..5 A1 designed, 6 socket wall / cut, 7 D-rod."""
import json, time, sys, numpy as np, manifold3d as mf
t0 = time.time()
CL = float(sys.argv[1]) if len(sys.argv) > 1 else 0.15
z = np.load("strong_a1.npz"); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64)
L0, RGB0, PAR0, K0 = z["l"], z["rgb"], z["parent"], z["kind"]
G = json.load(open("staff_geo.json")); m = np.array(G["m"]); d = np.array(G["d"]); nrm = np.array(G["nrm"])
A = nrm - (nrm @ d) * d; A /= np.linalg.norm(A); U = -A; B = np.cross(d, U)
ROD_R, FLAT = 2.25, 0.6; LF, UF = (-10.3, -0.3), (13.7, 28.3);   # fist intervals along t (skin within 4 mm of the axis)
T_UP = 29.0; T_TIP = G["tip_t"]; T_GOLD = T_TIP + 6.0
mf.set_circular_segments(96)
def xf(man, t):
    return man.transform(np.c_[U, B, d, m + t * d])
def dprism(r, flat_at, t_lo, t_hi, round_bottom=False):
    if round_bottom:   # hemisphere end at t_lo
        c = mf.Manifold.cylinder(t_hi - t_lo - r, r, r, 96).translate((0, 0, r))
        c = c + mf.Manifold.sphere(r, 96).translate((0, 0, r))
    else:
        c = mf.Manifold.cylinder(t_hi - t_lo, r, r, 96)
    box = mf.Manifold.cube((2 * r + 4, 2 * r + 4, t_hi - t_lo + 2)).translate((flat_at, -r - 2, -1))
    return xf(c - box, t_lo)
NONMODEL = []
def cyl(r, t_lo, t_hi):
    c = xf(mf.Manifold.cylinder(t_hi - t_lo, r, r, 96), t_lo).as_original(); NONMODEL.append(c.original_id()); return c
model = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32), face_id=np.arange(len(F), dtype=np.uint32)))
MODEL_ID = model.original_id(); print('model id', MODEL_ID)
sock = dprism(ROD_R + CL, ROD_R - FLAT + CL, -75, 75).refine_to_length(0.5).as_original(); NONMODEL.append(sock.original_id())
top = mf.Manifold.batch_boolean([model, cyl(25, T_UP, 95)], mf.OpType.Intersect)
tb = sorted(top.decompose(), key=lambda b: -b.volume())
top = [b for b in tb if b.bounding_box()[5] > 140][0]          # the body reaching the staff top (z 150)
print("staff top body vol %.1f bbox %s" % (top.volume(), np.round(top.bounding_box(), 1)))
# figure cut: socket along the whole axis + the staff top body + a 3.6 mm disc just above the upper fist (ribbon stubs)
cut = mf.Manifold.batch_boolean([sock, top, cyl(3.0, T_UP - 0.2, 95), cyl(3.6, T_UP - 0.7, T_UP + 0.2), cyl(3.6, -75, -44.0), cyl(ROD_R + 0.03, -75, LF[0]), cyl(ROD_R + 0.03, LF[1], UF[0]), cyl(ROD_R + 0.03, UF[1], 75)], mf.OpType.Add).as_original(); NONMODEL.append(cut.original_id())
fig = model - cut
bod = sorted(fig.decompose(), key=lambda b: -b.volume())
print("figure bodies", [round(b.volume(), 2) for b in bod[:6]], "-> keep the largest")
fig = bod[0]
# hidden sleeve: walls >= 1.2 mm round the socket inside each fist (the Tripo fists wrap only 53-73 % of the rod)
WALL = 1.2
sl = [dprism(ROD_R + CL + WALL, 99, a + 0.4, b - 0.4) for a, b in (LF, UF)]
sleeve = (mf.Manifold.batch_boolean(sl, mf.OpType.Add) - sock).as_original(); NONMODEL.append(sleeve.original_id()); SLEEVE_ID = sleeve.original_id()
v0 = fig.volume(); fig = fig + sleeve; print("sleeve added %.1f mm3 (new material outside the fists)" % (fig.volume() - v0))
rod = dprism(ROD_R, ROD_R - FLAT, T_TIP, T_UP + 0.6, round_bottom=True).refine_to_length(0.5).as_original(); rod_id = rod.original_id(); NONMODEL.append(rod_id)
staff = top + rod
def to_npz(man, path, extra_ids):
    mg = man.to_mesh(); V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); F2 = np.asarray(mg.tri_verts).astype(np.int64)
    ri, ro, fid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
    run = np.searchsorted(ri[1:], np.arange(len(F2)) * 3, side="right"); oid = ro[run]
    fm = ~np.isin(oid, NONMODEL)
    kind = np.zeros(len(F2), np.int8); kind[fm] = K0[fid[fm]]
    parent = np.full(len(F2), -1, np.int32); parent[fm] = PAR0[fid[fm]]
    rgb = np.zeros((len(F2), 3), np.uint8); rgb[fm] = RGB0[fid[fm]]
    l = np.full(len(F2), 5, np.int16); l[fm] = L0[fid[fm]]
    return V2, F2, l, rgb, parent, kind, oid, fm
V2, F2, l, rgb, par, kind, oid, fm = to_npz(fig, None, {})
# socket walls / cut faces: inherit the colour of the nearest face across (skin inside the fists) -> label from neighbours later (A3)
nm = ~fm; kind[nm] = 6; kind[oid == SLEEVE_ID] = 8; l[nm] = 0; rgb[nm] = (205, 140, 95)
np.savez("figure_a2.npz", v=V2.astype(np.float32), f=F2.astype(np.int32), l=l, rgb=rgb, parent=par, kind=kind)
print("figure: faces %d, vol %.0f, genus %d, status %s" % (len(F2), fig.volume(), fig.genus(), fig.status()))
V3, F3, l3, rgb3, par3, kind3, oid3, fm3 = to_npz(staff, None, {})
nm3 = ~fm3; kind3[nm3] = 7; l3[nm3] = 5; rgb3[nm3] = (187, 29, 17)
tf = (V3[F3].mean(1) - m) @ d
gold = nm3 & (tf < T_GOLD); l3[gold] = 3; rgb3[gold] = (230, 175, 40)   # gold tip band (as the A1 finial)
np.savez("staff_a2.npz", v=V3.astype(np.float32), f=F3.astype(np.int32), l=l3, rgb=rgb3, parent=par3, kind=kind3)
print("staff: faces %d, vol %.0f, genus %d, bodies %d, status %s" % (len(F3), staff.volume(), staff.genus(), len(staff.decompose()), staff.status()))
# assembled clearance: staff ∩ figure must be empty
inter = staff ^ fig if False else mf.Manifold.batch_boolean([staff, fig], mf.OpType.Intersect)
print("assembled overlap staff x figure: %.4f mm3" % inter.volume())
json.dump(dict(m=m.tolist(), d=d.tolist(), U=U.tolist(), B=B.tolist(), rod_r=ROD_R, flat=FLAT, clearance=CL, t_up=T_UP, t_tip=T_TIP,
               t_gold=T_GOLD, socket_r=ROD_R + CL, socket_flat_at=ROD_R - FLAT + CL), open("a2_frame.json", "w"), indent=1)
print("%.0f s" % (time.time() - t0))
