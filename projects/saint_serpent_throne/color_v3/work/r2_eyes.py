"""r2 eyes (owner circles: white ring round each eye). Clay-traced in the FRONT view (the face looks along +y; pupils
at the same depth): a 40 px/mm z-buffer height map h(x,z) of the front surface. Per eye, rays from the pupil centre
every 2 deg: from the pupil edge outward, the eyeball|lid crease = the first local minimum of h followed by a rise
>= 0.08 mm (the lid rim); where h rises straight off the pupil edge (top / bottom lids) the crease IS the pupil edge.
rho_c(theta) low-passed (circular, 6 harmonics) -> smooth almond. Eye white = rho < rho_c (pupil stays black);
where the opening is < 0.2 mm wider than the pupil there is no white (below print resolution).
Namam = current white outside the openings, opened 0.35 mm (drops the thin lid rims), kept >= 0.7 mm from the eye
whites (owner: skin gap >= 0.6 mm at the nose bridge). One 2D field S = max(eye, min(namam_sdf, gap)) sampled at every
vertex -> pipeline/conforming_cut.split on S = 0 -> smooth edges. Zone: within 1.8 mm of the openings; only white|skin
faces change. in/out: npz (v, f, l, cap).
r3 (owner 2026-12-14, art: each eye ONE white almond that includes the lid rims, V joined at the inner upper corners):
  r2_eyes.py SRC DST --outer   traces the OUTER crease (the valley where the lid rim meets the face, the first local
  minimum of the clay high-pass after the rim ridge), fits one parabola per lid, almond = eyeball + both rims; the
  namam is joined to the almonds by a smooth union (fillet --join mm, no gap rule); IoU vs the art white mask
  (registered by the two pupils) on the eye + V box -> r3_eyes.json, look/r3_eyes_field.png."""
import sys, json
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage.draw import polygon
sys.path[:0] = ["../../../../scripts", "../../../.."]
import meshops, pal
from pipeline import conforming_cut
OUTER = "--outer" in sys.argv
JOIN = float(sys.argv[sys.argv.index("--join") + 1]) if "--join" in sys.argv else 0.0
sys.argv = [a for i, a in enumerate(sys.argv) if a not in ("--outer", "--join") and not (i > 0 and sys.argv[i - 1] == "--join")]
GROOVE = float(sys.argv[sys.argv.index("--groove") + 1]) if "--groove" in sys.argv else 0.0
sys.argv = [a for i, a in enumerate(sys.argv) if a != "--groove" and not (i > 0 and sys.argv[i - 1] == "--groove")]
TAG = ("r4" if GROOVE > 0 else "r3") if OUTER else "r2"
src, dst = sys.argv[1], sys.argv[2]
z = np.load(src); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64); cap = z["cap"].astype(bool)
c = V[F].mean(1); nrm, area = meshops.face_normals_areas(V, F)
PPM = 40.0; X0, X1, Z0, Z1 = -10.0, 10.0, 111.0, 126.0
W_, H_ = int((X1 - X0) * PPM), int((Z1 - Z0) * PPM)
H = np.full((H_, W_), -np.inf); ID = np.full((H_, W_), -1)
sel = np.flatnonzero((c[:, 0] > X0 - 1) & (c[:, 0] < X1 + 1) & (c[:, 2] > Z0 - 1) & (c[:, 2] < Z1 + 1) & (nrm[:, 1] < 0.05) & (c[:, 1] < 6))
for i in sel:
    T = V[F[i]]; rr, cc = polygon((T[:, 2] - Z0) * PPM, (T[:, 0] - X0) * PPM, (H_, W_))
    if len(rr) == 0: continue
    dep = -T[:, 1].mean()
    if OUTER:   # r3: depth interpolated inside the triangle (the per-face mean made the crease trace noisy)
        try: co_ = np.linalg.solve(np.c_[T[:, 0], T[:, 2], np.ones(3)], -T[:, 1])
        except np.linalg.LinAlgError: continue
        dep = co_[0] * ((cc + 0.5) / PPM + X0) + co_[1] * ((rr + 0.5) / PPM + Z0) + co_[2]
        upd = dep > H[rr, cc]; H[rr[upd], cc[upd]] = dep[upd]; ID[rr[upd], cc[upd]] = i; continue
    upd = dep > H[rr, cc]; H[rr[upd], cc[upd]] = dep; ID[rr[upd], cc[upd]] = i
H = np.where(np.isfinite(H), H, np.nanmin(np.where(np.isfinite(H), H, np.nan)))
Hs = ndimage.gaussian_filter(H, 1.5)
LB = np.where(ID >= 0, L[np.maximum(ID, 0)], -1)
gx = (np.arange(W_) + 0.5) / PPM + X0; gz = (np.arange(H_) + 0.5) / PPM + Z0
GX, GZ = np.meshgrid(gx, gz)
rep = {"eyes": []}
EYE = np.full((H_, W_), -9.0)            # signed mm, + inside eye white
open_mask = np.zeros((H_, W_), bool)
rel_l = Hs - ndimage.gaussian_filter(H, 0.45 * PPM)       # clay high-pass: lid rims are ridges, the lid crease a valley
PUP = LB == pal.BLACK
relo = ndimage.gaussian_filter(H, 1.0) - ndimage.gaussian_filter(H, 0.6 * PPM)   # r3: rims = ridges, outer crease = valley


def pinned_fit(x, z, xa, za, xb, zb, deg=2, clip=0.12):
    """z(x) = chord(xa..xb) + (x-xa)(xb-x) poly(x): passes the corners exactly (pointed corners); outlier rejection"""
    t = (x - xa) / (xb - xa); ch = za + (zb - za) * t; w = (x - xa) * (xb - x)
    A = np.stack([w * x ** k for k in range(deg + 1)], 1); ok = np.ones(len(x), bool)
    for _ in range(3):
        co = np.linalg.lstsq(A[ok], (z - ch)[ok], rcond=None)[0]; r = np.abs(A @ co + ch - z); ok = r < clip
    f = lambda xx: za + (zb - za) * (xx - xa) / (xb - xa) + (xx - xa) * (xb - xx) * sum(co[k] * xx ** k for k in range(deg + 1))
    return f, int(ok.sum()), float(np.sqrt(np.mean(r[ok] ** 2)))


RIM_AMIN = float(__import__("os").environ.get("RIM_AMIN", "3.0"))   # v3: the new sculpt's rims are smaller pieces
RIM_T = 0.10   # 0.06/0.08: the right rim tip joins the cheek ridge (33-36 mm2 piece); 0.10: both rims clean crescents
DBG = False
ELL = (4.4, 2.8)
RIMS = []
FITS = []


def outer_almond(ctr):
    """white almond = eyeball + both lid rims, out to the OUTER crease, traced in the clay (relo)"""
    global EYE, open_mask
    box = np.hypot(GX - ctr[0], GZ - ctr[1]) < 7.0
    rim = (relo > RIM_T) & box
    edge_ = box & ~ndimage.binary_erosion(box)
    dd = np.hypot(GX - ctr[0], GZ - ctr[1])
    lab_r, nr = ndimage.label(rim)
    keep = []
    for k in range(1, nr + 1):
        m = lab_r == k
        if DBG: print("comp", k, m.sum() / PPM ** 2, dd[m].mean(), GX[m].mean() - ctr[0], (m & edge_).any())
        if not (RIM_AMIN * PPM * PPM < m.sum() < 9.0 * PPM * PPM): continue   # the rim crescents (5.7 mm2 at 150 mm; v3 rims 1.7-2.5 mm2 pieces)
        dm = dd[m].mean(); xm = GX[m].mean()
        if 1.4 < dm < 3.0 and abs(xm - ctr[0]) < 2.0: keep.append(k)   # the lid rims: crescents round the pupil
    R = np.isin(lab_r, keep)
    RIMS.append(R)
    ys, xs_ = np.nonzero(R); px = gx[xs_]; pz = gz[ys]
    side = np.sign(-ctr[0])                                   # +1: the nose is at +x
    io = np.argmax(-side * px); ii_ = np.argmax(side * px)    # outer tip, inner end of the rims
    xo, zo_ = px[io], pz[io]; xi, zi = px[ii_], pz[ii_]
    xa, za, xb, zb = (xo, zo_, xi, zi) if xo < xi else (xi, zi, xo, zo_)
    cols = np.arange(xa + 0.15, xb - 0.15, 1 / PPM); pts = {1: [], -1: []}
    for x in cols:
        ix = int((x - X0) * PPM); zl = za + (zb - za) * (x - xa) / (xb - xa); j0 = int((zl - Z0) * PPM)
        colR = R[:, ix]; colv = relo[:, ix]
        for d in (1, -1):
            js = np.arange(j0, j0 + d * int(3.0 * PPM), d); js = js[(js >= 0) & (js < H_)]
            on = np.flatnonzero(colR[js])
            if not len(on): continue
            # the last rim pixel of the first rim run, then the valley (local minimum) within 0.5 mm beyond it
            run_end = on[0]
            while run_end + 1 < len(js) and colR[js[run_end + 1]]: run_end += 1
            seg = js[run_end:run_end + int(0.5 * PPM)]
            if len(seg) < 3: continue
            jv = seg[int(np.argmin(colv[seg]))]
            pts[d].append((x, (jv + 0.5) / PPM + Z0))
    out = {"pupil_centre_xz": [round(float(v), 2) for v in ctr], "corners_xz": [[round(float(xa), 2), round(float(za), 2)], [round(float(xb), 2), round(float(zb), 2)]]}
    f = {}
    for d in (1, -1):
        P = np.array(pts[d]); f[d], n, rms = pinned_fit(P[:, 0], P[:, 1], xa, za, xb, zb)
        out["upper_lid_pts_rms" if d == 1 else "lower_lid_pts_rms"] = [n, round(rms, 3)]
        rep.setdefault("trace", []).append({d: [P[:, 0].tolist(), P[:, 1].tolist()]})
    FITS.append((np.array(pts[1]), np.array(pts[-1]), xa, za, xb, zb, float(ctr[0])))
    inside = (GX > xa) & (GX < xb)
    up = f[1](GX) - GZ; lo = GZ - f[-1](GX)
    E_ = np.where(inside, np.minimum(up, lo), -np.hypot(np.minimum(np.abs(GX - xa), np.abs(GX - xb)), 0.01) - 0.01)
    EYE = np.maximum(EYE, E_); open_mask |= E_ > 0
    out["almond_w_h_mm"] = [round(float(xb - xa), 2), round(float(f[1](ctr[0]) - f[-1](ctr[0])), 2)]
    return out


for pc in ([-4.22, 116.75], [4.18, 116.79]):   # v3 pupils (area-weighted black centroids)
    pup = PUP & (np.hypot(GX - pc[0], GZ - pc[1]) < 2.2)
    cy, cx = ndimage.center_of_mass(pup); ctr = np.array([cx / PPM + X0, cy / PPM + Z0])
    # column scan: from the pupil edge (or the eye axis) up / down to the first lid-rim ridge; crease = the valley before it
    xs = np.arange(ctr[0] - 4.6, ctr[0] + 4.6, 1 / PPM); zz = {1: np.full(len(xs), np.nan), -1: np.full(len(xs), np.nan)}
    zo = {1: np.full(len(xs), np.nan), -1: np.full(len(xs), np.nan)}
    j0 = int((ctr[1] - Z0) * PPM)
    for k, x in enumerate(xs):
        ix = int((x - X0) * PPM); col = rel_l[:, ix]; pcol = PUP[:, ix]
        for d in (1, -1):
            j = j0
            while pcol[j] and abs(j - j0) < 2.5 * PPM: j += d
            seg = np.arange(j, j + d * int(2.6 * PPM), d); seg = seg[(seg >= 0) & (seg < H_)]; p = col[seg]
            pk = [i for i in range(2, min(len(p) - 2, int(1.6 * PPM))) if p[i] > 0.02 and p[i] >= p[i - 2:i + 3].max()]
            if not pk: continue
            i_min = int(np.argmin(p[:pk[0] + 1]))
            if (i_min >= 4 or j != j0) and i_min < pk[0] - 1: zz[d][k] = (seg[i_min] + 0.5) / PPM + Z0
            # outer crease: first local minimum after the rim ridge, clearly below the ridge
            for i in range(pk[0] + 2, len(p) - 3):
                if p[i] <= p[i - 3:i + 4].min() and p[i] < p[pk[0]] - 0.03:
                    zo[d][k] = (seg[i] + 0.5) / PPM + Z0; break
    fits = {}
    if OUTER:
        rep.setdefault("eyes", []); rep["eyes"].append(outer_almond(ctr)); continue
    for d in (1, -1):
        ok = np.isfinite(zz[d]); co = np.polyfit(xs[ok] - ctr[0], zz[d][ok], 2)
        r = np.abs(np.polyval(co, xs[ok] - ctr[0]) - zz[d][ok]); ok2 = ok.copy(); ok2[ok] = r < 0.12
        fits[d] = np.polyfit(xs[ok2] - ctr[0], zz[d][ok2], 2)   # deg 2: cubic extrapolated the outer corners 1 mm wrong (L -8.77, R 7.02)
        rms = float(np.sqrt(np.mean((np.polyval(fits[d], xs[ok2] - ctr[0]) - zz[d][ok2]) ** 2)))
        fits[(d, "n")] = (int(ok2.sum()), round(rms, 3))
    tt = np.arange(-5, 5, 0.005); g = np.polyval(fits[1], tt) - np.polyval(fits[-1], tt); i0 = len(tt) // 2
    def corner(rng):
        for i in rng:
            if g[i] <= 0: return tt[i]
        return tt[list(rng)][np.argmin(g[list(rng)])]   # lids never cross: the thinnest point
    xc = np.array([corner(range(i0, -1, -1)), corner(range(i0, len(tt)))])
    t = GX - ctr[0]
    up = np.polyval(fits[1], t) - GZ; lo = GZ - np.polyval(fits[-1], t)
    E_ = np.minimum(up, lo); E_ = np.where((t > xc[0]) & (t < xc[1]), E_, -np.abs(E_) - 0.01)
    EYE = np.maximum(EYE, E_)
    open_mask |= E_ > 0
    rep.setdefault("trace", []).append({d: [xs.tolist(), np.where(np.isfinite(zz[d]), zz[d], -1).tolist()] for d in (1, -1)})
    rep["eyes"].append({"pupil_centre_xz": [round(float(v), 2) for v in ctr], "corners_x": [round(float(v + ctr[0]), 2) for v in xc],
                        "upper_lid_pts_rms": fits[(1, "n")], "lower_lid_pts_rms": fits[(-1, "n")],
                        "almond_h_at_pupil_mm": round(float(np.polyval(fits[1], 0) - np.polyval(fits[-1], 0)), 2)})
OPEN0 = open_mask.copy()
# namam: current white outside the openings, opened, gap to the eye whites
GAP = float(sys.argv[3]) if len(sys.argv) > 3 else 0.65  # owner: skin gap >= 0.6 mm between the eye whites and the namam
d_open = ndimage.distance_transform_edt(~open_mask) / PPM
r_op = int(round(0.3 * PPM)); yy, xx = np.mgrid[-r_op:r_op + 1, -r_op:r_op + 1]; disk = xx ** 2 + yy ** 2 <= r_op ** 2
# clay: the namam is a raised relief (high-pass of the height map > 0). The V stem between the eyes sits OVER the
# almonds' inner corners, so there the namam is the raised white (not "far from the almond"); elsewhere the lid rims
# (a 0.55 mm band round the almond) are taken off the white.
rel = Hs - ndimage.gaussian_filter(H, 0.8 * PPM)
raised = ndimage.binary_opening(rel > 0.0, structure=disk)
e0, e1 = rep["eyes"][0], rep["eyes"][1]
xa = e0["pupil_centre_xz"][0] + 1.8; xb = e1["pupil_centre_xz"][0] - 1.8
stem = (GX > xa) & (GX < xb)
Wm = (LB == pal.WHITE) & np.where(stem, raised, (d_open > 0.55) & (raised | (d_open > 2.4)))
Wm = ndimage.binary_opening(Wm, structure=disk)
lab_, nlab = ndimage.label(Wm)
Nm = lab_ == (np.argmax(np.bincount(lab_[lab_ > 0])) if nlab else 0)    # the V (largest piece); lid-rim wings dropped
Nm = ndimage.binary_fill_holes(Nm)
near = d_open < 2.4
rep["stem_window_x"] = [round(float(xa), 2), round(float(xb), 2)]
sdf_n = (ndimage.distance_transform_edt(Nm) - ndimage.distance_transform_edt(~Nm)) / PPM
d_nam = ndimage.distance_transform_edt(~Nm) / PPM
if not OUTER:
    EYE = np.minimum(EYE, d_nam - GAP)
eyewhite = (EYE > 0) & ~PUP
open_mask = EYE > 0
if OUTER:   # smooth union (fillet JOIN mm): the V merges into the inner upper corners of the almonds
    # clay: the rims' inner tips stop 0.3-0.5 mm short of the V (inner-corner valley); the art joins them there. Bridge =
    # morphological closing (radius JOIN/2 mm: round fillets) of almond | V, kept ONLY within 1.2 mm of each inner upper
    # corner; elsewhere the clay crease between the V arm and the upper rim stays skin.
    icn = np.array([e["corners_xz"][1] if e["corners_xz"][1][0] > e["pupil_centre_xz"][0] else e["corners_xz"][0] for e in rep["eyes"]])
    dcn = np.min([np.hypot(GX - x_, GZ - (z_ + 0.4)) for x_, z_ in icn], axis=0)
    win = (dcn < 1.5) & (GZ > icn[np.argmin([np.hypot(GX - x_, 0 * GZ) for x_, _ in icn], axis=0), 1] + 0.05)  # upper side only
    dA = ndimage.distance_transform_edt(~(EYE > 0)) / PPM; dV = ndimage.distance_transform_edt(~Nm) / PPM
    U = (EYE > 0) | Nm
    Bm = (dA < JOIN / 2) & (dV < JOIN / 2) & win & ~U          # the valley strip that touches both the almond and the V
    if JOIN <= 0: Bm[:] = False   # owner 2026-12-14: join only where the clay joins (default: no bridge, report it)
    if JOIN > 0: Bm = ndimage.binary_opening(ndimage.binary_closing(Bm | (U & win), iterations=4), iterations=4) & win
    if GROOVE > 0:
        # r4 (owner circles: the inner LOWER corners beside the V tip): the clay groove between each almond's inner
        # corner and the V stem -> white. Region = the notch the closing (radius GROOVE/2) fills, kept only where the
        # clay is a valley (relo < 0.01): the white edge is the groove's far side, not an arc.
        # the almond's inner corner (the rim tip) is moved along its own height to the V's edge and both lids are
        # re-fitted (same clay-traced points, pinned at the outer tip and the new inner corner): the almond meets the
        # V as in the art; the edges stay the traced lid curves except the last <= GROOVE mm at the inner corner.
        EYE2 = np.full_like(EYE, -9.0); rep["groove_refit"] = []
        for pu, pl, xa_, za_, xb_, zb_, xc_ in FITS:
            left = xc_ < 0.3
            xi_, zi_ = (xb_, zb_) if left else (xa_, za_)
            jz = int((zi_ - Z0) * PPM); xs_ = gx; row = Nm[jz]
            cand = np.flatnonzero(row & ((xs_ > xi_) if left else (xs_ < xi_)) & (np.abs(xs_ - xi_) < GROOVE))
            if len(cand):
                xv = xs_[cand.min()] + 0.10 if left else xs_[cand.max()] - 0.10
            else:
                xv = xi_
            if left: xb2, zb2, xa2, za2 = xv, zi_, xa_, za_
            else: xa2, za2, xb2, zb2 = xv, zi_, xb_, zb_
            fu, nu_, ru = pinned_fit(pu[:, 0], pu[:, 1], xa2, za2, xb2, zb2)
            fl, nl_, rl = pinned_fit(pl[:, 0], pl[:, 1], xa2, za2, xb2, zb2)
            ins = (GX > xa2) & (GX < xb2)
            E_ = np.where(ins, np.minimum(fu(GX) - GZ, GZ - fl(GX)), -np.hypot(np.minimum(np.abs(GX - xa2), np.abs(GX - xb2)), 0.01) - 0.01)
            EYE2 = np.maximum(EYE2, E_)
            rep["groove_refit"].append({"inner_corner_moved_mm": round(float(abs(xv - xi_)), 3), "new_inner_corner_xz": [round(float(xv), 2), round(float(zi_), 2)],
                                        "upper_rms": round(ru, 3), "lower_rms": round(rl, 3)})
        G = (EYE2 > 0) & ~(EYE > 0)
        EYE = EYE2
        G &= ~U
        Bm |= G
        rep["groove_white_mm2_per_eye"] = [round(float((G & (GX < 0.3)).sum()) / PPM ** 2, 3), round(float((G & (GX >= 0.3)).sum()) / PPM ** 2, 3)]
    sdf_b = (ndimage.distance_transform_edt(Bm) - ndimage.distance_transform_edt(~Bm)) / PPM
    S = np.maximum(np.maximum(EYE, sdf_n), sdf_b)
    rep["bridge_mm2"] = round(float((Bm & ~U).sum()) / PPM ** 2, 3)
    rep["bridge_per_eye_mm2"] = [round(float((Bm & ~U & (np.sign(GX - 0.3) == sg)).sum()) / PPM ** 2, 3) for sg in (-1, 1)]
    rep["join_fillet_mm"] = JOIN; rep["gap_namam_to_almond_mm_before_join"] = round(float(d_nam[EYE > 0].min()), 3)
else:
    S = np.maximum(EYE, sdf_n)
S = ndimage.gaussian_filter(S, 1.2)
rep["gap_rule_mm"] = GAP
zone2d = (ndimage.distance_transform_edt(~OPEN0) / PPM) < 2.4
# per-vertex field (front projection)
vx = (V[:, 0] - X0) * PPM - 0.5; vz = (V[:, 2] - Z0) * PPM - 0.5
inb = (vx >= 0) & (vx < W_ - 1) & (vz >= 0) & (vz < H_ - 1) & (V[:, 1] < 4)
Sv = np.full(len(V), np.nan); Zv = np.zeros(len(V), bool)
Sv[inb] = ndimage.map_coordinates(S, [vz[inb], vx[inb]], order=1)
Zv[inb] = ndimage.map_coordinates(zone2d.astype(float), [vz[inb], vx[inb]], order=0) > 0.5
# hidden / grazing vertices (side walls of the V, eye corners seen edge-on) get a front-projected value that belongs to
# the surface in front of them: replace it by the harmonic extension of the visible values over the mesh.
Hv = np.full(len(V), np.inf); Hv[inb] = ndimage.map_coordinates(H, [vz[inb], vx[inb]], order=0)
vn = np.zeros_like(V); fn, _ = meshops.face_normals_areas(V, F)
for k in range(3): np.add.at(vn, F[:, k], fn)
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
vis = (-V[:, 1] >= Hv - 0.04) & (vn[:, 1] < -0.35)
from scipy.sparse import coo_matrix
E = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; ez = Zv[E].all(1); E = E[ez]
G = coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(len(V), len(V))).tocsr()
deg = np.maximum(np.asarray(G.sum(1)).ravel(), 1)
hid = Zv & ~vis
Sh = np.where(Zv, Sv, 0.0)
for it in range(400):
    Sh = np.where(hid, (G @ Sh) / deg, Sh)
rep["hidden_zone_verts"] = int(hid.sum())
s = np.where(Zv, Sh, np.nan)
V2, F2, (L2, cap2), ncut = conforming_cut.split(V, F, s, [L, cap.astype(np.int8)])
F2 = np.asarray(F2, np.int64); L2 = np.asarray(L2).astype(np.int64); cap2 = np.asarray(cap2).astype(bool)
nn = len(V2) - len(V)
s2 = np.r_[np.where(np.isfinite(s), s, 0), np.zeros(nn)]; z2 = np.r_[np.isfinite(s), np.ones(nn, bool)]
m = z2[F2].all(1) & ((L2 == pal.WHITE) | (L2 == pal.SKIN)) & ~cap2
L2[m] = np.where(s2[F2][m].mean(1) > 0, pal.WHITE, pal.SKIN)
a2 = meshops.face_areas(V2, F2)
# white specks the cut leaves near the eyes (< 0.3 mm2, below print resolution; the cleanup's protect box skips them) -> skin
from scipy.sparse import coo_matrix as _coo
from scipy.sparse.csgraph import connected_components as _cc
c2_ = V2[F2].mean(1); fa_, fb_, _ = meshops.face_adjacency(F2, len(V2))
box = (np.abs(c2_[:, 0]) < 10) & (c2_[:, 2] > 113) & (c2_[:, 2] < 123) & (c2_[:, 1] < 4)
wm = (L2 == pal.WHITE) & box; sw_ = wm[fa_] & wm[fb_]
_, cpw = _cc(_coo((np.ones(sw_.sum()), (fa_[sw_], fb_[sw_])), shape=(len(F2), len(F2))), directed=False)
caw = np.bincount(cpw[wm], weights=a2[wm], minlength=cpw.max() + 1)
spk = wm & (caw[cpw] < 0.3)
L2[spk] = pal.SKIN; rep["white_specks_to_skin_mm2"] = round(float(a2[spk].sum()), 3)
# checks: gap eye white -> namam white (3D, vertices), boundary teeth (2D distance of boundary vertices to the S=0 line)
c2 = V2[F2].mean(1)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
wf = (L2 == pal.WHITE) & (c2[:, 2] > 110) & (c2[:, 2] < 135) & (c2[:, 1] < 4) & (np.abs(c2[:, 0]) < 12)
fa2, fb2, _ = meshops.face_adjacency(F2, len(V2)); sw = wf[fa2] & wf[fb2]
_, cp2 = connected_components(coo_matrix((np.ones(sw.sum()), (fa2[sw], fb2[sw])), shape=(len(F2), len(F2))), directed=False)
ca = np.bincount(cp2[wf], weights=a2[wf], minlength=cp2.max() + 1)
big = int(np.argmax(ca)); nw = wf & (cp2 == big); ew = wf & (cp2 != big)
rep["white_pieces_mm2"] = sorted([round(float(x), 2) for x in ca[ca > 0]], reverse=True)[:8]
gap = cKDTree(V2[np.unique(F2[nw])]).query(V2[np.unique(F2[ew])], workers=-1)[0] if ew.any() else np.array([np.inf])
rep.update({"cut_faces": int(ncut), "zone_faces": int(m.sum()), "eye_white_mm2": round(float(a2[ew].sum()), 2),
            "white_in_zone_before_mm2": round(float(area[np.isfinite(s)[F].all(1) & (L == pal.WHITE)].sum()), 2),
            "white_in_zone_after_mm2": round(float(a2[m & (L2 == pal.WHITE)].sum()), 2), "min_gap_eye_white_to_namam_mm": round(float(gap.min()), 3)})
print(json.dumps({k: v for k, v in rep.items() if k != "trace"}, indent=1))
json.dump(rep, open(f"{TAG}_eyes.json", "w"), indent=1)
np.savez(dst, v=V2, f=F2.astype(np.int32), l=L2.astype(np.int8), cap=cap2)
from PIL import Image
im = np.zeros((H_, W_, 3), np.uint8); im[..., :] = (np.clip((Hs - Hs.min()) / np.ptp(Hs), 0, 1) * 200)[..., None].astype(np.uint8)
im[eyewhite] = (255, 255, 255); im[S > 0 & ~eyewhite] = im[S > 0 & ~eyewhite]
im[(np.abs(S) < 0.02)] = (255, 0, 0)
im[ndimage.binary_dilation(rel > 0) & ~(rel > 0) & near] = (0, 160, 255)
for R_ in RIMS: im[R_ & ~eyewhite] = (255, 200, 0)
for tr in rep.get("trace", []):
    for d in ("1", "-1", 1, -1):
        if d not in tr: continue
        for x_, z_ in zip(*tr[d]):
            if z_ > 0:
                ii, jj = int((z_ - Z0) * PPM), int((x_ - X0) * PPM)
                if 0 <= ii < H_ and 0 <= jj < W_: im[ii, jj] = (0, 255, 0)
Image.fromarray(im[::-1]).resize((W_ * 2, H_ * 2), Image.NEAREST).save(f"look/{TAG}_eyes_field.png")
