"""A2b build: NO sleeves; natural open C-grip made strong by a smooth outward offset of the HAND skin near the
socket (max OFF mm, smoothstep falloff in distance from the axis, along the axis and away from non-skin);
D-flat turned to face the BODY (hidden); A1 rod/ribbon remnants near the axis relabelled / cut.
strong_a1.npz -> figure_a2b.npz + staff_a2b.npz + a2b_frame.json.   python a2b_build.py [OFF=0.5] [CL=0.15]
kind: 0 Tripo, 1..5 A1 designed, 6 socket wall / cut, 7 D-rod, 9 thickened hand (Tripo face moved)."""
import json, time, sys, numpy as np, manifold3d as mf
from scipy.spatial import cKDTree
t0 = time.time()
OFF = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
CL = float(sys.argv[2]) if len(sys.argv) > 2 else 0.15
OFF_BODY = float(sys.argv[3]) if len(sys.argv) > 3 else OFF   # hidden body/palm side may take more (A2b: 0.9)
z = np.load("strong_a1.npz"); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64)
L0, RGB0, PAR0, K0 = z["l"], z["rgb"], z["parent"], z["kind"].copy()
G = json.load(open("staff_geo.json")); m = np.array(G["m"]); d = np.array(G["d"]); nrm = np.array(G["nrm"])
A = nrm - (nrm @ d) * d; A /= np.linalg.norm(A); U0 = -A; B0 = np.cross(d, U0)
ROD_R, FLAT = 2.25, 0.6; LF, UF = (-10.3, -0.3), (13.7, 28.3)
T_UP = 29.0; T_TIP = G["tip_t"]; T_GOLD = T_TIP + 6.0
# ---- 1. flat direction = body direction (mean torso offset from the axis, perpendicular to d)
c0 = V[F].mean(1); P = c0 - m; tt = P @ d; Pp = P - np.outer(tt, d); rr = np.linalg.norm(Pp, axis=1)
sel = (np.abs(tt) < 30) & (rr > 6); bd = Pp[sel].mean(0); bd -= (bd @ d) * d; U = bd / np.linalg.norm(bd); B = np.cross(d, U)
ROT = np.degrees(np.arctan2(U @ B0, U @ U0)); print("flat turned %.1f deg from the A2 side (towards the body)" % ROT)
# ---- 2. hand offset: skin vertices near the socket
def sstep(e0, e1, x):
    s = np.clip((x - e0) / (e1 - e0), 0, 1); return s * s * (3 - 2 * s)
nv = len(V); skin_f = L0 == 0
vskin = np.zeros(nv, bool); vskin[F[skin_f].ravel()] = True
vnon = np.zeros(nv, bool); vnon[F[~skin_f].ravel()] = True
pv = V - m; tv = pv @ d; rv_ = np.linalg.norm(pv - np.outer(tv, d), axis=1)
w_t = np.maximum(sstep(LF[0] - 1.2, LF[0] + 0.6, tv) * (1 - sstep(LF[1] - 0.6, LF[1] + 1.2, tv)),
                 sstep(UF[0] - 1.2, UF[0] + 0.6, tv) * (1 - sstep(UF[1] - 0.6, UF[1] + 0.5, tv)))
w_r = 1 - sstep(5.5, 7.5, rv_)
cand = np.where(vskin & ~vnon & (w_t > 0) & (w_r > 0) & (rv_ > ROD_R + 0.05))[0]
# distance to the nearest non-skin vertex (cuff / rod seam) -> fade 0..1.5 mm so the cuff joint stays smooth
nonv = np.where(vnon)[0]; kd_non = cKDTree(V[nonv])
dn, _ = kd_non.query(V[cand], distance_upper_bound=3.0); dn = np.minimum(dn, 3.0)
# rod seam: non-skin neighbours that are ROD (red, kind 1) should NOT stop the offset (the rod goes away) -> use the
# distance to non-skin NON-rod vertices instead
rod_f = (L0 == 5) | (K0 == 1)
vrod = np.zeros(nv, bool); vrod[F[rod_f].ravel()] = True
nonv2 = np.where(vnon & ~vrod)[0]; kd2 = cKDTree(V[nonv2]); dn2, _ = kd2.query(V[cand], distance_upper_bound=3.0); dn2 = np.minimum(dn2, 3.0)
w_l = sstep(0.0, 1.5, dn2)
pc_ = pv[cand] - np.outer(tv[cand], d); ca = (pc_ @ U) / np.maximum(np.linalg.norm(pc_, axis=1), 1e-9)   # cos(angle from the body side)
w_side = OFF + (OFF_BODY - OFF) * sstep(-0.1, 0.7, ca)
w = w_side * w_t[cand] * w_r[cand] * w_l
# smooth vertex normals (area-weighted, then averaged in a 0.8 mm ball) so creases move in parallel, not into each other
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
vn = np.zeros_like(V); np.add.at(vn, F[:, 0], fn); np.add.at(vn, F[:, 1], fn); np.add.at(vn, F[:, 2], fn)
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
skv = np.where(vskin)[0]; kd_s = cKDTree(V[skv])
nb = kd_s.query_ball_point(V[cand], 0.8)
ns = np.array([vn[skv[i]].mean(0) for i in nb]); ns /= np.maximum(np.linalg.norm(ns, axis=1, keepdims=True), 1e-12)
# keep the offset outward from the axis side too (never push into the socket)
V[cand] += ns * w[:, None]
moved = np.zeros(nv); moved[cand] = w
fm_moved = moved[F].max(1) > 0.05; K0[fm_moved & (K0 == 0)] = 9
print("hand offset: %d vertices moved, max %.2f mm, median of moved %.2f mm, faces tagged kind 9: %d" % ((w > 0.01).sum(), w.max(), np.median(w[w > 0.01]), (K0 == 9).sum()))
mf.set_circular_segments(96)
def xf(man, t):
    return man.transform(np.c_[U, B, d, m + t * d])
def dprism(r, flat_at, t_lo, t_hi, round_bottom=False):
    if round_bottom:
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
print("model status", model.status(), "genus", model.genus())
sock = dprism(ROD_R + CL, ROD_R - FLAT + CL, -75, 75).refine_to_length(0.5).as_original(); NONMODEL.append(sock.original_id())
top = mf.Manifold.batch_boolean([model, cyl(25, T_UP, 95)], mf.OpType.Intersect)
tb = sorted(top.decompose(), key=lambda b: -b.volume())
top = [b for b in tb if b.bounding_box()[5] > 140][0]
print("staff top body vol %.1f" % top.volume())
# the A1 round rod (r 2.25) is removed everywhere (also inside the fists: no red sliver behind the flat); the D-key
# inside the fists is the hand material between the flat and r = socket (the flat faces the body = palm side)
cut = mf.Manifold.batch_boolean([sock, top, cyl(3.0, T_UP - 0.2, 95), cyl(3.6, T_UP - 0.7, T_UP + 0.2), cyl(3.6, -75, -44.0),
                                 cyl(ROD_R + 0.03, -75, LF[0]), cyl(ROD_R + 0.03, LF[1], UF[0]), cyl(ROD_R + 0.03, UF[1], 75)], mf.OpType.Add).as_original()
NONMODEL.append(cut.original_id())
# the A1 rod sliver behind the flat (the key) is kept only where the hand covers the flat side (skin within 45 deg of
# U at r 2.3..4.5); elsewhere it stuck out of the fists as tan plates (A2b render 1)
sk = (L0 == 0) & np.isin(K0, (0, 9)); cs = V[F[sk]].mean(1) - m; ts = cs @ d; xs_ = cs @ U; ys_ = cs @ B; rs = np.hypot(xs_, ys_)
cov = sk.copy(); cv = (rs > 2.3) & (rs < 4.5) & (xs_ > 0.7 * rs)
tb = np.arange(LF[0], UF[1] + 0.25, 0.25); hit = np.zeros(len(tb), bool)
for i, a in enumerate(tb): hit[i] = ((ts[cv] > a - 0.25) & (ts[cv] < a + 0.25)).sum() >= 3
cuts = []
for a in tb[~hit]:
    if LF[0] <= a <= LF[1] or UF[0] <= a <= UF[1]: cuts.append(cyl(ROD_R + 0.03, a - 0.13, a + 0.13))
print("key sliver cut where the hand does not cover the flat side: %d of %d 0.25 mm steps" % (len(cuts), int(((tb >= LF[0]) & (tb <= LF[1]) | (tb >= UF[0]) & (tb <= UF[1])).sum())))
if cuts:
    kc = mf.Manifold.batch_boolean(cuts, mf.OpType.Add).as_original(); NONMODEL.append(kc.original_id()); cut = (cut + kc).as_original(); NONMODEL.append(cut.original_id())
fig = model - cut
bod = sorted(fig.decompose(), key=lambda b: -b.volume())
print("figure bodies", [round(b.volume(), 2) for b in bod[:6]], "-> keep the largest")
fig = bod[0]
rod = dprism(ROD_R, ROD_R - FLAT, T_TIP, T_UP + 0.6, round_bottom=True).refine_to_length(0.5).as_original(); NONMODEL.append(rod.original_id())
staff = top + rod
def to_npz(man):
    mg = man.to_mesh(); V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); F2 = np.asarray(mg.tri_verts).astype(np.int64)
    ri, ro, fid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
    run = np.searchsorted(ri[1:], np.arange(len(F2)) * 3, side="right"); oid = ro[run]
    fm = ~np.isin(oid, NONMODEL)
    kind = np.zeros(len(F2), np.int8); kind[fm] = K0[fid[fm]]
    parent = np.full(len(F2), -1, np.int32); parent[fm] = PAR0[fid[fm]]
    rgb = np.zeros((len(F2), 3), np.uint8); rgb[fm] = RGB0[fid[fm]]
    l = np.full(len(F2), 5, np.int16); l[fm] = L0[fid[fm]]
    return V2, F2, l, rgb, parent, kind, oid, fm
V2, F2, l, rgb, par, kind, oid, fm = to_npz(fig)
nm = ~fm; kind[nm] = 6; l[nm] = 0; rgb[nm] = (205, 140, 95)
# red remnants of the A1 rod / ribbon left on the figure near the axis (fist ends) -> skin (the socket key material)
cf = V2[F2].mean(1) - m; tf = cf @ d; rf = np.linalg.norm(cf - np.outer(tf, d), axis=1)
rem = (l == 5) & (rf < 3.6) & (tf > LF[0] - 3) & (tf < T_UP + 1)
print("red remnant faces near the axis relabelled skin: %d" % rem.sum())
l[rem] = 0; rgb[rem] = (205, 140, 95); kind[rem] = 6
np.savez("figure_a2b.npz", v=V2.astype(np.float32), f=F2.astype(np.int32), l=l, rgb=rgb, parent=par, kind=kind)
print("figure: faces %d, vol %.0f, genus %d, bodies %d, status %s" % (len(F2), fig.volume(), fig.genus(), len(fig.decompose()), fig.status()))
V3, F3, l3, rgb3, par3, kind3, oid3, fm3 = to_npz(staff)
nm3 = ~fm3; kind3[nm3] = 7; l3[nm3] = 5; rgb3[nm3] = (187, 29, 17)
tf3 = (V3[F3].mean(1) - m) @ d
gold = nm3 & (tf3 < T_GOLD); l3[gold] = 3; rgb3[gold] = (230, 175, 40)
np.savez("staff_a2b.npz", v=V3.astype(np.float32), f=F3.astype(np.int32), l=l3, rgb=rgb3, parent=par3, kind=kind3)
print("staff: faces %d, vol %.0f, genus %d, bodies %d, status %s" % (len(F3), staff.volume(), staff.genus(), len(staff.decompose()), staff.status()))
inter = mf.Manifold.batch_boolean([staff, fig], mf.OpType.Intersect)
print("assembled overlap staff x figure: %.4f mm3" % inter.volume())
json.dump(dict(m=m.tolist(), d=d.tolist(), U=U.tolist(), B=B.tolist(), rod_r=ROD_R, flat=FLAT, clearance=CL, t_up=T_UP, t_tip=T_TIP,
               t_gold=T_GOLD, socket_r=ROD_R + CL, socket_flat_at=ROD_R - FLAT + CL, flat_turn_deg=float(ROT), hand_offset_max=OFF),
          open("a2b_frame.json", "w"), indent=1)
print("%.0f s" % (time.time() - t0))
