"""A2c build: ROUND rod 4.0 mm + round socket 4.3 mm (clearance 0.15 radial) through both fists; hidden depth stop +
rotation key at the TOP of the upper fist (red collar on the staff seats on a flat landing; 1.0 x 1.0 x 1.2 tab on the
landing, body side; matching notch +0.15 in the collar underside); figure from RAW (no A1 rod => no plates / strips),
old Tripo rod remnants outside the hand removed by small wedge cuts; A2b hand offset (0.5 visible / 0.9 body side).
raw150.npz (figure) + strong_a1.npz (staff top above T_UP) -> figure_a2c.npz, staff_a2c.npz, a2c_frame.json.
    python a2c_build.py [OFF=0.5] [OFF_BODY=0.9] [CL=0.15] [RC=3.9]
kind: 0 Tripo, 1..5 A1 designed (staff top), 6 socket wall / cut, 7 round rod, 8 collar + notch (staff) / key tab
(figure), 9 thickened hand (Tripo face moved)."""
import json, time, sys, numpy as np, manifold3d as mf
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
t0 = time.time()
OFF = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
OFF_BODY = float(sys.argv[2]) if len(sys.argv) > 2 else 0.9
CL = float(sys.argv[3]) if len(sys.argv) > 3 else 0.15
RC = float(sys.argv[4]) if len(sys.argv) > 4 else 3.9          # collar radius (staff), seats on the fist top
WEDGE = sys.argv[5] if len(sys.argv) > 5 else "safe"           # remnant wedges: off | safe (r <= 2.6, red rod-like faces only) | all (v1: notched knuckles)
ROD_R = 2.0; R_S = ROD_R + CL                                    # rod 4.0, socket 4.3
TAB = (2.2, 3.2, 0.5, 1.2)                                       # tab r0, r1, half width, height above the landing
G0 = json.load(open("a2b_frame.json")); m, d, U, B = (np.array(G0[k]) for k in ("m", "d", "U", "B"))
T_UP, T_TIP = G0["t_up"], G0["t_tip"]; T_GOLD = T_TIP + 6.0
LF, UF = (-10.3, -0.3), (13.7, 28.3)
z = np.load("raw150.npz"); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64)
L0, RGB0, PAR0, K0 = z["l"], z["rgb"], z["parent"], z["kind"].astype(np.int8).copy()
print("raw: faces %d" % len(F))
# ---- 1. A2b hand offset (same code, raw labels; the Tripo rod = red faces)
def sstep(e0, e1, x):
    s = np.clip((x - e0) / (e1 - e0), 0, 1); return s * s * (3 - 2 * s)
nv = len(V); skin_f = L0 == 0
vskin = np.zeros(nv, bool); vskin[F[skin_f].ravel()] = True
vnon = np.zeros(nv, bool); vnon[F[~skin_f].ravel()] = True
pv = V - m; tv = pv @ d; rv_ = np.linalg.norm(pv - np.outer(tv, d), axis=1)
w_t = np.maximum(sstep(LF[0] - 1.2, LF[0] + 0.6, tv) * (1 - sstep(LF[1] - 0.6, LF[1] + 1.2, tv)),
                 sstep(UF[0] - 1.2, UF[0] + 0.6, tv) * (1 - sstep(UF[1] - 0.6, UF[1] + 0.5, tv)))
w_r = 1 - sstep(5.5, 7.5, rv_)
cand = np.where(vskin & ~vnon & (w_t > 0) & (w_r > 0) & (rv_ > R_S + 0.05))[0]
vrod = np.zeros(nv, bool); vrod[F[L0 == 5].ravel()] = True
nonv2 = np.where(vnon & ~vrod)[0]; kd2 = cKDTree(V[nonv2]); dn2, _ = kd2.query(V[cand], distance_upper_bound=3.0); dn2 = np.minimum(dn2, 3.0)
w_l = sstep(0.0, 1.5, dn2)
pc_ = pv[cand] - np.outer(tv[cand], d); ca = (pc_ @ U) / np.maximum(np.linalg.norm(pc_, axis=1), 1e-9)
w = (OFF + (OFF_BODY - OFF) * sstep(-0.1, 0.7, ca)) * w_t[cand] * w_r[cand] * w_l
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
vn = np.zeros_like(V); np.add.at(vn, F[:, 0], fn); np.add.at(vn, F[:, 1], fn); np.add.at(vn, F[:, 2], fn)
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
skv = np.where(vskin)[0]; kd_s = cKDTree(V[skv]); nb = kd_s.query_ball_point(V[cand], 0.8)
ns = np.array([vn[skv[i]].mean(0) for i in nb]); ns /= np.maximum(np.linalg.norm(ns, axis=1, keepdims=True), 1e-12)
V[cand] += ns * w[:, None]
moved = np.zeros(nv); moved[cand] = w; K0[(moved[F].max(1) > 0.05) & (K0 == 0)] = 9
print("hand offset: %d vertices moved, max %.2f mm, median %.2f mm" % ((w > 0.01).sum(), w.max(), np.median(w[w > 0.01])))
# ---- 2. landing height: per 30 deg sector the top of the upper hand (skin vertices r R_S..RC+CL) after the offset
pv = V - m; tv = pv @ d; xv = pv @ U; yv = pv @ B; rv_ = np.hypot(xv, yv); av = np.degrees(np.arctan2(yv, xv))
sv = vskin & (rv_ > R_S) & (rv_ < RC + CL) & (tv > UF[0] + 6) & (tv < T_UP + 2)
tops = []
for a0 in range(-180, 180, 30):
    q = sv & (av >= a0) & (av < a0 + 30); tops.append(tv[q].max() if q.any() else np.nan)
tops = np.array(tops); print("upper fist top per 30 deg sector (0 = body side): " + " ".join("%d:%.2f" % (a + 15, v) for a, v in zip(range(-180, 180, 30), tops)))
qb = sv & (np.abs(av) < 12) & (rv_ > TAB[0]) & (rv_ < TAB[1])
t_body = tv[qb].max() if qb.any() else np.nan
# v3: landing below EVERY sector top (full contact ring, no gap under the collar, the tab root fully in the hand);
# v1/v2 used the 35th percentile (26.66): gap under the collar at y0 and the tab root showed below it at y35/y90
T_SEAT = float(min(np.nanmin(tops) - 0.05, t_body - 0.4))
print("body-side top under the tab %.2f; landing T_SEAT = %.2f (lowest sector top - 0.05)" % (t_body, T_SEAT))
# ---- 3. old staff remnants outside the hand: Tripo faces red/gold with outward radial normals at r R_S..3.0 -> wedge cuts
c = V[F].mean(1) - m; tc = c @ d; xc = c @ U; yc = c @ B; rc = np.hypot(xc, yc); ac = np.degrees(np.arctan2(yc, xc))
fnu = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
radial = ((fnu @ U) * xc + (fnu @ B) * yc) / np.maximum(rc, 1e-9)
vr = np.hypot(pv @ U, pv @ B); rmaxf = vr[F].max(1)
axial = np.abs(fnu @ d)
if WEDGE == "all":
    old = np.isin(L0, (5, 3)) & (rc > R_S - 0.1) & (rc < 3.0) & (radial > 0.6) & (tc > -44) & (tc < T_SEAT); RMAXC = 3.0; skn = (L0 == 0)
else:   # rod-like = red, normal radial (> 0.85) and nearly perpendicular to the axis, r <= 2.6; any other face caps the cut
    old = (L0 == 5) & (rc > R_S - 0.1) & (rc < 2.6) & (radial > 0.85) & (axial < 0.35) & (tc > -44) & (tc < T_SEAT); RMAXC = 2.6
    skn = (L0 != 5) | (radial < 0.85) | (axial >= 0.35)
    if WEDGE == "off": old[:] = False
AW, TW = 10.0, 0.5
cells = {}
for i in np.where(old)[0]:
    k = (int(np.floor((ac[i] + 180) / AW)), int(np.floor(tc[i] / TW))); cells[k] = max(cells.get(k, 0), rmaxf[i])
mf.set_circular_segments(96)
def xf(man, t):
    return man.transform(np.c_[U, B, d, m + t * d])
NONMODEL = []
def reg(man):
    man = man.as_original(); NONMODEL.append(man.original_id()); return man
def cyl(r, t_lo, t_hi):
    return reg(xf(mf.Manifold.cylinder(t_hi - t_lo, r, r, 96), t_lo))
wedges, capped = [], 0
for (ka, kt), rmax in cells.items():
    a0, a1 = -180 + ka * AW - 1.0, -180 + (ka + 1) * AW + 1.0; t_lo, t_hi = kt * TW - 0.05, (kt + 1) * TW + 0.05
    rcut = min(RMAXC, rmax + 0.08)
    sk = skn & (tc > t_lo - 0.3) & (tc < t_hi + 0.3) & (ac > a0 - 5) & (ac < a1 + 5) & (rc > R_S)
    if sk.any() and rc[sk].min() - 0.05 < rcut:
        rcut = rc[sk].min() - 0.05; capped += 1
    if rcut <= R_S + 0.02: continue
    aa = np.radians(np.linspace(a0, a1, 7)); pts = [(0.0, 0.0)] + [(rcut / np.cos(np.radians(1.0 + AW / 12)) * np.cos(q), rcut / np.cos(np.radians(1.0 + AW / 12)) * np.sin(q)) for q in aa]
    wedges.append(xf(mf.Manifold.extrude(mf.CrossSection([pts]), t_hi - t_lo), t_lo))
print("wedge mode %s; old-staff remnant cells (10 deg x 0.5 mm, Tripo rod-like faces at r %.2f..%.1f): %d, wedges cut %d, capped by other faces %d" % (WEDGE, R_S, RMAXC, len(cells), len(wedges), capped))
# ---- 4. figure
model = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32), face_id=np.arange(len(F), dtype=np.uint32)))
print("raw model status", model.status(), "bodies", len(model.decompose()))
zs = np.load("strong_a1.npz"); VS = zs["v"].astype(np.float64); FS = zs["f"].astype(np.int64)
LS, RGBS, PARS, KS = zs["l"], zs["rgb"], zs["parent"], zs["kind"]
smodel = mf.Manifold(mf.Mesh(vert_properties=VS.astype(np.float32), tri_verts=FS.astype(np.uint32), face_id=np.arange(len(FS), dtype=np.uint32)))
top = mf.Manifold.batch_boolean([smodel, cyl(25, T_UP, 95)], mf.OpType.Intersect)
top = [b for b in sorted(top.decompose(), key=lambda b: -b.volume()) if b.bounding_box()[5] > 140][0]
print("staff top (strong_a1 above t %.1f) vol %.1f" % (T_UP, top.volume()))
sock = reg(xf(mf.Manifold.cylinder(T_SEAT + 75 + 0.01, R_S, R_S, 96), -75).refine_to_length(0.5))
# collar cut only up to the collar top (v1 cut r 4.05 to t 95 and gouged a hair lock at t 34-42); above it r 3.0 as A2b
cut = reg(mf.Manifold.batch_boolean([sock, top, cyl(RC + CL, T_SEAT, T_UP + 0.5), cyl(3.0, T_UP + 0.4, 95), cyl(3.6, -75, -44.0)] + wedges, mf.OpType.Add))
def tabbox(r0, r1, hw, t_lo, t_hi):
    return mf.Manifold.cube((r1 - r0, 2 * hw, t_hi - t_lo)).translate((r0, -hw, 0)).transform(np.c_[UK, BK, d, m + t_lo * d])
fig0 = model - cut
# the collar slides down from above: above the collar top a hair lock lies at r 3.44 on the body side (v2 insertion
# sweep: 570 hits) -> collar radius per 5 deg = min(RC, hair r - 0.2); the key goes where the full collar fits
# (>= 3.85 over +-20 deg) and the hand is under the tab, nearest to the body side
f0b = sorted(fig0.decompose(), key=lambda q: -q.volume())[0]; Vh = np.asarray(f0b.to_mesh().vert_properties)[:, :3].astype(float) - m
th, xh, yh = Vh @ d, Vh @ U, Vh @ B; rh = np.hypot(xh, yh); ah = np.degrees(np.arctan2(yh, xh))
hz = (th > T_UP + 0.4) & (th < 70) & (rh < 6)
AG = np.arange(-180, 180, 5.0)
def adiff(a, b): return (a - b + 180) % 360 - 180
hmin = np.array([rh[hz & (np.abs(adiff(ah, g)) < 10)].min() if (hz & (np.abs(adiff(ah, g)) < 10)).any() else 9.0 for g in AG])
allowed = np.minimum(RC, hmin - 0.2)
cands = []
for g in AG:
    full = allowed[np.abs(adiff(AG, g)) <= 20].min() >= 3.85
    qh = vskin & (np.abs(adiff(av, g)) < 10) & (rv_ > TAB[0]) & (rv_ < TAB[1]) & (tv > UF[0] + 6) & (tv < T_UP + 2)
    htop = tv[qh].max() if qh.any() else -99
    if full and htop > T_SEAT + 0.3: cands.append((abs(g), g, htop))
# v4: among the candidates pick the angle whose 1 mm tab root lies most inside the hand (v3: 55 deg -> 0.89 mm3, the
# rest showed below the collar), ties -> nearest to the body side
def root_vol(g):
    u = np.cos(np.radians(g)) * U + np.sin(np.radians(g)) * B; b = np.cross(d, u)
    bx = mf.Manifold.cube((TAB[1] - TAB[0], 2 * TAB[2], 1.0)).translate((TAB[0], -TAB[2], 0)).transform(np.c_[u, b, d, m + (T_SEAT - 1.0) * d])
    return mf.Manifold.batch_boolean([f0b, bx], mf.OpType.Intersect).volume()
scored = sorted(((-round(root_vol(g), 2), a_, g) for a_, g, h_ in cands))
print("tab root volume by candidate angle: " + " ".join("%d:%.2f" % (g, -v) for v, a_, g in sorted(scored, key=lambda q: q[2])))
KEY = float(scored[0][2]) if cands else 0.0
print("hair clearance above the collar: min r %.2f at %d deg; collar r narrowed to %.2f there; key angle %.0f deg from the body side (candidates %d)" % (hmin.min(), AG[np.argmin(hmin)], allowed.min(), KEY, len(cands)))
UK = np.cos(np.radians(KEY)) * U + np.sin(np.radians(KEY)) * B; BK = np.cross(d, UK)
tab = reg(tabbox(TAB[0], TAB[1], TAB[2], T_SEAT - 1.0, T_SEAT + TAB[3]))
under = mf.Manifold.batch_boolean([fig0, reg(tabbox(TAB[0], TAB[1], TAB[2], T_SEAT - 1.0, T_SEAT))], mf.OpType.Intersect).volume()
print("key tab root inside the hand (1.00 mm3 possible): %.2f mm3" % under)
fig = fig0 + tab
bod = sorted(fig.decompose(), key=lambda b: -b.volume())
for b in bod[1:12]:
    bb = np.array(b.bounding_box()); cc = (bb[:3] + bb[3:]) / 2 - m; tt = cc @ d
    print("  dropped body vol %.3f mm3 at t %.1f r %.1f" % (b.volume(), tt, np.linalg.norm(cc - tt * d)))
print("figure bodies %d -> keep the largest (%.0f mm3)" % (len(bod), bod[0].volume()))
fig = bod[0]
# ---- 5. staff: round rod (gold bottom), red collar T_SEAT..T_UP+0.5 with the key notch, strong_a1 top
rod = (mf.Manifold.cylinder(T_UP + 0.6 - T_TIP - ROD_R, ROD_R, ROD_R, 96).translate((0, 0, ROD_R)) + mf.Manifold.sphere(ROD_R, 96).translate((0, 0, ROD_R)))
rod = reg(xf(rod, T_TIP).refine_to_length(0.5))
ra = np.interp(np.arange(-180, 180, 2.5), np.r_[AG - 360, AG, AG + 360], np.r_[allowed, allowed, allowed])
pts = [(q * np.cos(np.radians(g)), q * np.sin(np.radians(g))) for g, q in zip(np.arange(-180, 180, 2.5), ra)]
collar = reg(xf(mf.Manifold.extrude(mf.CrossSection([pts]), T_UP + 0.5 - T_SEAT), T_SEAT))
print("collar radius %.2f..%.2f (profile per 2.5 deg)" % (ra.min(), ra.max()))
notch = reg(tabbox(ROD_R - 0.01, TAB[1] + CL, TAB[2] + CL, T_SEAT - 0.5, T_SEAT + TAB[3] + CL))
staff = (top + rod + collar) - notch
def to_npz(man, K, L, RGB, PAR):
    mg = man.to_mesh(); V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); F2 = np.asarray(mg.tri_verts).astype(np.int64)
    ri, ro, fid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
    run = np.searchsorted(ri[1:], np.arange(len(F2)) * 3, side="right"); oid = ro[run]
    fm = ~np.isin(oid, NONMODEL)
    kind = np.zeros(len(F2), np.int8); kind[fm] = K[fid[fm]]
    parent = np.full(len(F2), -1, np.int32); parent[fm] = PAR[fid[fm]]
    rgb = np.zeros((len(F2), 3), np.uint8); rgb[fm] = RGB[fid[fm]]
    l = np.full(len(F2), 5, np.int16); l[fm] = L[fid[fm]]
    return V2, F2, l, rgb, parent, kind, oid, fm
V2, F2, l, rgb, par, kind, oid, fm = to_npz(fig, K0, L0, RGB0, PAR0)
nm = ~fm; kind[nm] = 6; l[nm] = 0; rgb[nm] = (205, 140, 95)
kind[oid == tab.original_id()] = 8
# remaining old-staff faces near the axis (leftover pieces): Tripo red/gold faces at r < 3.0 in the fist span, outward
cf = V2[F2].mean(1) - m; tf = cf @ d; xf_ = cf @ U; yf_ = cf @ B; rf = np.hypot(xf_, yf_)
e = np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]]); ar = np.linalg.norm(e, axis=1) / 2; nu = e / np.maximum(2 * ar[:, None], 1e-12)
rad = ((nu @ U) * xf_ + (nu @ B) * yf_) / np.maximum(rf, 1e-9)
lo = fm & np.isin(l, (5, 3)) & (rf < 3.0) & (tf > -44) & (tf < T_SEAT + 0.5)
lo_out = lo & (rad > 0.6)
def pieces(mask):
    idx = np.where(mask)[0]
    if not len(idx): return []
    fv = F2[idx]; n = len(idx); rows = np.repeat(np.arange(n), 3); cols = fv.ravel()
    A = coo_matrix((np.ones(3 * n), (rows, cols)), shape=(n, len(V2))).tocsr(); C = (A @ A.T)
    k, lab = connected_components(C, directed=False)
    out = []
    for j in range(k):
        s = idx[lab == j]; out.append(dict(faces=int(len(s)), area=float(ar[s].sum()), t=float(tf[s].mean()), r_max=float(rf[s].max()), proud=float(rf[s].max() - R_S)))
    return sorted(out, key=lambda p: -p["area"])
P_all = pieces(lo); P_out = pieces(lo_out)
print("leftover old-staff faces (Tripo red/gold, r < 3.0, t -44..seat): %d faces %.2f mm2 in %d pieces; facing out: %d pieces, largest %s" % (
    lo.sum(), ar[lo].sum(), len(P_all), len(P_out), P_out[0] if P_out else "none"))
for p in P_all[:6]: print("   piece", {k: round(v, 2) for k, v in p.items()})
# relabel remaining red near the axis (Tripo paint on finger gaps / socket lip) to skin, as A2b did
rem = (l == 5) & (rf < 3.6) & (tf > LF[0] - 3) & (tf < T_SEAT + 1); l[rem] = 0; rgb[rem] = (205, 140, 95)
print("red faces near the axis relabelled skin: %d (%.2f mm2)" % (rem.sum(), ar[rem].sum()))
red_far = (l == 5); print("red faces left on the figure: %d, %.1f mm2 (cuff gems); nearest to the axis r %.1f" % (red_far.sum(), ar[red_far].sum(), rf[red_far].min() if red_far.any() else -1))
np.savez("figure_a2c.npz", v=V2.astype(np.float32), f=F2.astype(np.int32), l=l, rgb=rgb, parent=par, kind=kind)
print("figure: faces %d, vol %.0f, genus %d, bodies %d, status %s" % (len(F2), fig.volume(), fig.genus(), len(fig.decompose()), fig.status()))
V3, F3, l3, rgb3, par3, kind3, oid3, fm3 = to_npz(staff, KS, LS, RGBS, PARS)
nm3 = ~fm3; kind3[nm3] = 7; l3[nm3] = 5; rgb3[nm3] = (187, 29, 17)
kind3[np.isin(oid3, (collar.original_id(), notch.original_id()))] = 8
tf3 = (V3[F3].mean(1) - m) @ d
gold = (kind3 == 7) & (tf3 < T_GOLD); l3[gold] = 3; rgb3[gold] = (230, 175, 40)
np.savez("staff_a2c.npz", v=V3.astype(np.float32), f=F3.astype(np.int32), l=l3, rgb=rgb3, parent=par3, kind=kind3)
print("staff: faces %d, vol %.0f, genus %d, bodies %d, status %s" % (len(F3), staff.volume(), staff.genus(), len(staff.decompose()), staff.status()))
inter = mf.Manifold.batch_boolean([staff, fig], mf.OpType.Intersect)
print("assembled overlap staff x figure: %.4f mm3" % inter.volume())
# seat contact: landing area = figure faces facing +d at t = T_SEAT within the collar
land = (np.abs(tf - T_SEAT) < 0.01) & ((nu @ d) > 0.99) & (rf < RC + CL)
print("landing (depth stop) contact area under the collar: %.2f mm2 (collar ring %.2f mm2)" % (ar[land].sum(), np.pi * (RC ** 2 - R_S ** 2)))
# insertion sweep: the staff above the seat slides down along -d; any figure surface above the staff's lowest point in
# each (x, y) cell (0.25 mm) would block it
pS = V3 - m; tS = pS @ d; xS = pS @ U; yS = pS @ B; g = 0.25
sel = tS > T_SEAT - 0.01
key = lambda x, y: (np.floor(x / g).astype(np.int64) * 100000 + np.floor(y / g).astype(np.int64))
ks = key(xS[sel], yS[sel]); order = np.argsort(ks); ks, tmin = ks[order], tS[sel][order]
uk, st = np.unique(ks, return_index=True); tlow = np.minimum.reduceat(tmin, st)
pF = V2 - m; kf = key(pF @ U, pF @ B); tF = pF @ d
pos = np.searchsorted(uk, kf); ok = (pos < len(uk)); ok[ok] = uk[pos[ok]] == kf[ok]
blk = np.zeros(len(V2), bool); blk[ok] = tF[ok] > tlow[pos[ok]] + 0.05
xg, yg = np.floor((pF @ U) / g).astype(np.int64), np.floor((pF @ B) / g).astype(np.int64)
inner = blk.copy()
for dx in (-1, 0, 1):
    for dy in (-1, 0, 1):
        k2 = (xg + dx) * 100000 + (yg + dy); p2 = np.searchsorted(uk, k2); o2 = p2 < len(uk); o2[o2] = uk[p2[o2]] == k2[o2]; inner &= o2
rb = np.hypot((pF @ U)[blk], (pF @ B)[blk])
print("insertion sweep raw hits %d (r %.2f..%.2f: the r %.2f cut wall = grid aliasing); hits well inside the footprint: %d" % (blk.sum(), rb.min() if blk.any() else -1, rb.max() if blk.any() else -1, RC + CL, inner.sum()))
blk = inner
print("insertion sweep: figure vertices in the staff-top's path above it: %d (r of nearest %.2f)" % (blk.sum(), np.hypot((pF @ U)[blk], (pF @ B)[blk]).min() if blk.any() else -1))
json.dump(dict(m=m.tolist(), d=d.tolist(), U=U.tolist(), B=B.tolist(), rod_r=ROD_R, clearance=CL, socket_r=R_S, t_up=T_UP, t_tip=T_TIP,
               t_gold=T_GOLD, t_seat=T_SEAT, collar_r=RC, tab=dict(r0=TAB[0], r1=TAB[1], half_w=TAB[2], h=TAB[3], angle_deg=KEY), collar_profile=[[float(g), float(q)] for g, q in zip(AG, allowed)],
               notch=dict(r0=ROD_R, r1=TAB[1] + CL, half_w=TAB[2] + CL, h=TAB[3] + CL), hand_offset=OFF, hand_offset_body=OFF_BODY,
               lower_fist=LF, upper_fist=UF, leftover_pieces=P_out[:5]), open("a2c_frame.json", "w"), indent=1)
print("%.0f s" % (time.time() - t0))
