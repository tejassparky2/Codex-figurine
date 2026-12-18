"""Second jhumka on her RIGHT ear (owner 2026-12-19: "please copy and paste same strenged strong earring with all our fix").
The left jhumka + every strengthening piece of a6_keel.py (1.0 1.3) is rebuilt from b4, mirrored onto the right ear (mirror plane
+ ICP of the mirrored left ear onto the right ear, ear_check/mirror_T.npy), turned about the stud so it hangs straight down like the
left one, moved onto her measured right lobe tip, and joined to the final bride.  usage: a8_copy_jhumka.py OUT.npz [--dry]"""
import sys, numpy as np, manifold3d as m3
sys.path.insert(0, "scripts/qa"); from joint_relief import mk, back
RD = "projects/couple_bust_glasses_saree/ready/"
# --- rebuild the left assembly exactly as a6_keel.py 1.0 1.3 did on b4
src = open(RD + "a6_keel.py").read().split("C=B+add+plate+spine+link")[0]
sys.argv = [sys.argv[0], "1.0", "1.3"] + sys.argv[1:]
exec(src)
# a6 cut the earring at z 79.6 (TOP), which leaves out the gold stud on the lobe: take it too (narrow column on the lobe's front:
# stud axis u -0.35, t < -0.3 = in front of the lobe centre t 0.7), so the copy has stud + gap + disc like the left ear (owner:
# "please compare from opposite ear")
col = hull([P(x, z, t) for x in (-2.3, 1.7) for z in (79.3, 82.9) for t in (-3.2, -0.3)])
parts = (B ^ (bx + col)).decompose(); E = min(parts, key=lambda d: abs(d.bounding_box()[2] - 68.4))
studs = [d for d in parts if d.bounding_box()[2] > 79.0 and d.volume() > 0.05]     # any stud piece the box cuts free
for d in studs: E = E + d
print("stud pieces", [round(d.volume(), 2) for d in studs])
print("earring with stud: z %.2f - %.2f" % (E.bounding_box()[2], E.bounding_box()[5]))
A = E + add + plate + spine + link          # E carries b4 face ids (gold), the rest are new (skin)
T = np.load(RD + "ear_check/mirror_T.npy"); M, t = T[:, :3], T[:, 3]
stud_l = cen + u * -0.35 + [0, 0, 80.8]; stud_r = M @ stud_l + t
d = M @ [0, 0, -1.]; ax = np.cross(d, [0, 0, -1.]); s = np.linalg.norm(ax); c = d @ [0, 0, -1.]
K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); Rc = np.eye(3) + K + K @ K * ((1 - c) / s ** 2)
M2 = Rc @ M; t2 = Rc @ (t - stud_r) + stud_r
# owner circle 2026-12-19 "It's not hanging on year please measure correctly": the ICP fit also matched cheek and put the copy
# 4 mm in front of her lobe. Lobe tips measured as the lowest point of the thin ear flap (skin < 3.2 mm thick, rays through the
# mesh, ear_check/lobe.py): left (b4, before any strengthening) 31.46,-22.14,79.15 = where the stud enters; right 21.39,2.97,82.06.
# The copy is moved so the mirrored left lobe tip lands on the right lobe tip.
L_TIP = np.array([31.46, -22.14, 79.15]); R_TIP = np.array([21.39, 2.97, 82.06])
t2 = t2 + (R_TIP - (M2 @ L_TIP + t2)); print("moved so the stud hangs from her right lobe tip", R_TIP)
# lobe tip alone left the stud buried in the lobe (owner: "compare from opposite ear"): fit the mirrored LEFT EAR FLAP (thin skin
# only, no cheek: ear_check/lobe.py) onto the right ear flap, then hang straight down from the stud again
from scipy.spatial import cKDTree
FL = np.load(RD + "ear_check/flap_left.npy"); FR = np.load(RD + "ear_check/flap_right.npy"); TR = cKDTree(FR); TL = cKDTree(FL)
for it in range(80):
    X = FL @ M2.T + t2; d, k = TR.query(X); w = d < max(np.percentile(d, 80), 0.05)
    a, q = X[w], FR[k[w]]; ca, cq = a.mean(0), q.mean(0); U_, S_, Vt = np.linalg.svd((a - ca).T @ (q - cq)); Rd = Vt.T @ U_.T
    if np.linalg.det(Rd) < 0: Vt[-1] *= -1; Rd = Vt.T @ U_.T
    M2 = Rd @ M2; t2 = Rd @ t2 + (cq - Rd @ ca)
d, _ = TR.query(FL @ M2.T + t2); d2, _ = TL.query((FR - t2) @ np.linalg.inv(M2).T)
print("ear flap fit: left->right median %.3f p80 %.3f, right->left median %.3f mm" % (np.median(d), np.percentile(d, 80), np.median(d2)))
sr0 = M2 @ stud_l + t2; dd = M2 @ [0, 0, -1.]; ax = np.cross(dd, [0, 0, -1.]); s_ = np.linalg.norm(ax); c_ = dd @ [0, 0, -1.]
if s_ > 1e-6:
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); Rc2 = np.eye(3) + K + K @ K * ((1 - c_) / s_ ** 2)
    M2 = Rc2 @ M2; t2 = Rc2 @ (t2 - sr0) + sr0; print("hang straight again: turned %.1f deg about the stud" % np.degrees(np.arcsin(s_)))
print("right stud", stud_r.round(2), "hang tilt corrected by %.1f deg" % np.degrees(np.arcsin(s)))
A2 = A.transform(np.c_[M2, t2].tolist())
print("assembly volume left %.1f right %.1f mm3" % (A.volume(), A2.volume()))
b = np.load(RD + "bride/bride.npz"); Zf = {k: b[k] for k in ("v", "f", "l", "cap", "brush_gold")}; j = m3.Manifold.reserve_ids(1)
F = mk(Zf["v"], Zf["f"], j)
E2 = E.transform(np.c_[M2, t2].tolist())
print("earring (no keel) volume %.1f, inside her body %.2f mm3; whole copy inside her %.1f mm3" % (E2.volume(), (E2 ^ F).volume(), (A2 ^ F).volume()))
g = np.load(RD + "groom/groom.npz"); G = mk(g["v"], g["f"], m3.Manifold.reserve_ids(1))
print("copy x groom overlap %.3f mm3" % (A2 ^ G).volume())
from scipy.spatial import cKDTree
pa = np.asarray(A2.to_mesh().vert_properties)[:, :3]; dg, _ = cKDTree(g["v"]).query(pa); print("closest groom distance %.2f mm" % dg.min())
if "--dry" in sys.argv: sys.exit()
C = F + A2; p = sorted(C.decompose(), key=lambda q: -q.volume()); print("bodies", [round(q.volume(), 2) for q in p[:3]])
o = p[0].to_mesh(); r = np.asarray(o.run_index) // 3; ff = np.asarray(o.tri_verts).astype("i8"); vv = np.asarray(o.vert_properties)[:, :3].astype(float); fid = np.asarray(o.face_id).astype("i8")
lab = np.zeros(len(ff), "i8"); cap = np.zeros(len(ff), bool); bg = np.zeros(len(ff), bool)
for a, cc, q in zip(r[:-1], r[1:], np.asarray(o.run_original_id)):
    if q == j: lab[a:cc] = Zf["l"][fid[a:cc]]; cap[a:cc] = Zf["cap"][fid[a:cc]]; bg[a:cc] = Zf["brush_gold"][fid[a:cc]]
    elif q == i: lab[a:cc] = Z["l"][fid[a:cc]]; bg[a:cc] = Z["brush_gold"][fid[a:cc]]      # the earring itself, as on the left
    else: lab[a:cc] = 0                                                                     # strengthening = skin
# the left jhumka has Tripo's gold stud between disc and lobe; the copy has only the (skin) link bar there, which shows: print it
# like the earring (purple, brushed gold), only the new faces above the disc top near the stud axis
ztop = np.asarray(E2.to_mesh().vert_properties)[:, 2].max(); ce = vv[ff].mean(1); sr = M2 @ stud_l + t2
tab = (lab == 0) & ~cap & (ce[:, 2] > ztop - 0.6) & (np.hypot(ce[:, 0] - sr[0], ce[:, 1] - sr[1]) < 2.2)
new = np.ones(len(ff), bool)
for a, cc, q in zip(r[:-1], r[1:], np.asarray(o.run_original_id)):
    if q in (j, i): new[a:cc] = False
tab &= new; lab[tab] = 4; bg[tab] = True; print("stud tab faces -> purple + brushed gold:", tab.sum())
np.savez(sys.argv[-1] if not sys.argv[-1].startswith("-") else RD + "work/b15.npz", v=vv, f=ff, l=lab, cap=cap, brush_gold=bg)
print("faces", len(ff), "labels", np.unique(lab, return_counts=True))
