"""l3_corner.py IN.npz OUT.npz [DBG.jpg] : r8l, her RIGHT eye OUTER corner (owner 2026-12-21: "eyes has skin patch and few side eyes white
gone more then its clay").  Cause: r8e rebuilt the crossing Tripo corner (t16_fill, new faces skin), t11 put the designed band end on it,
then r8f bare_edge --fix (circle 5, "thin black line") turned the band's lower part on the fill to skin.  Left: a skin wedge INSIDE the
clay opening between the band and the white (face frame a -6.7 .. -5.9, the white ended at a -6.3 while the opening runs to -6.65).
Face frame (frame_r8.json), PPM px/mm, window a A0..A1, b B0..B1:
  1. band lower edge per column = lowest black pixel with b > -0.2 (the band remnant above the upper-lid crease);
  2. lower margin per column = scanning down from b -0.15, the first pixel whose face normal turns up (n.up > UPT = the lower-lid wall, t17
     rule), a in [A_LO, -5.75], + the existing white's lower edge for a in [-6.0, A1]; ONE robust quadratic through them;
  3. target T = (a > A_LO) & (b > lower) & (b < band + 0.04) & recess (grey-closing depth > DMIN, the clay opening) | existing white,
     largest component touching the existing white, SDF smoothed (gaussian SIG mm);
  4. conforming cut along T (face_trace.cut_split, tmin 0.06) for front vertices (within DZ of the face-frame surface) in the window;
  5. SKIN faces with centroid in T (front, a < A1) -> WHITE.  Black, iris, lids outside T, the other eye: never touched."""
import sys, os, json
import numpy as np, cv2
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
import importlib.util
sp_ = importlib.util.spec_from_file_location("f3", os.path.join(HERE, "f3_eyes.py")); f3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(f3)
E = lambda k, d: float(os.environ.get(k, d))
PPM = int(E("PPM", 200)); A0, A1, B0, B1 = E("A0", -6.95), E("A1", -5.75), E("B0", -0.8), E("B1", 0.5)
A_LO = E("A_LO", -6.72); UPT = E("UPT", 0.3); DMIN = E("DMIN", 0.02); SIG = E("SIG", 0.03); DZ = E("DZ", 0.6); OVER = E("OVER", 0.04)
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
extra = {k: z[k] for k in z.files if k not in ("v", "f", "l")}
o, eu, ev, en = fgrid.frame(); C = V[F].mean(1); keep = np.linalg.norm(C - o, axis=1) < 16
N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-30)
# depth (recess) on a wider grid, cropped to the window
gw = fgrid.grid(V, F, keep, o, eu, ev, en, A0 - 0.8, A1 + 0.8, B0 - 0.6, B1 + 0.6, PPM)
hw = np.where(gw["fid"] >= 0, gw["h"], np.nanmin(gw["h"])); k = int(round(0.9 * PPM)) | 1; depw = ndi.grey_closing(hw, size=(k, k)) - hw
pad = int(round(0.8 * PPM)), int(round(0.6 * PPM))
g = fgrid.grid(V, F, keep, o, eu, ev, en, A0, A1, B0, B1, PPM); fid = g["fid"]; ok = fid >= 0; f = np.clip(fid, 0, None)
dep = depw[pad[1]:pad[1] + g["H"], pad[0]:pad[0] + g["W"]]
lab = np.where(ok, L[f], -1); nup = np.where(ok, N[f] @ ev, 0); A = g["a"][0]; B = g["b"][:, 0]; AA, BB = g["a"], g["b"]
rep = {}
# 1 band lower edge
band = np.full(len(A), np.nan)
for j in range(len(A)):
    bk = np.flatnonzero((lab[:, j] == 1) & (B > -0.2))
    if len(bk): band[j] = B[bk.max()]
okb = np.isfinite(band); rep["band_end_a"] = round(float(A[okb].min()), 3)
band_s = band.copy(); band_s[okb] = ndi.gaussian_filter1d(band[okb], 0.03 * PPM)
BANDFIT = int(E("BANDFIT", 0)); A_END = E("A_END", -6.70); A_KEEP = E("A_KEEP", -5.8); LASHW = E("LASHW", 0.42)
if BANDFIT:   # r8l: ONE smooth band lower edge = quadratic through the accepted band edge (a in [-5.85, A1+]) and the fold under the thin band end
    gb = fgrid.grid(V, F, keep, o, eu, ev, en, A0, -4.9, B0, 1.0, PPM); lb_ = np.where(gb["fid"] >= 0, L[np.clip(gb["fid"], 0, None)], -1); Ab = gb["a"][0]; Bb = gb["b"][:, 0]
    px, py = [], []
    for j in range(len(Ab)):
        if not ((-6.66 <= Ab[j] <= -6.30) or (-5.86 <= Ab[j] <= -4.95)): continue
        c_ = lb_[:, j]; bk = np.flatnonzero((c_ == 1) & (Bb > -0.2))
        if not len(bk): continue
        t_ = bk.min(); b_ = t_
        while b_ + 1 < len(c_) and c_[b_ + 1] == 1: b_ += 1
        px.append(Ab[j]); py.append(Bb[b_])
    px, py = np.array(px), np.array(py); cfb = np.polyfit(px, py, 2); rb = py - np.polyval(cfb, px)
    rep["band_fit"] = dict(points=int(len(px)), resid_p50_max=[round(float(np.percentile(np.abs(rb), 50)), 3), round(float(np.abs(rb).max()), 3)],
                           lower_at=[round(float(np.polyval(cfb, a_)), 3) for a_ in (-6.7, -6.5, -6.3, -6.1, -5.9, -5.8)])
    band_s = np.where(A >= A_END, np.polyval(cfb, A), np.nan); okb = np.isfinite(band_s); OVER = 0.0
# 2 lower margin
xs, ys, src = [], [], []
i0 = int(np.argmin(np.abs(B - (-0.15))))
for j in range(len(A)):
    if A[j] < A_LO or A[j] > A1: continue
    wh = np.flatnonzero(lab[:, j] == 2)
    if A[j] > -6.0 and len(wh):
        xs.append(A[j]); ys.append(B[wh.max()]); src.append(1); continue
    for i in range(i0, len(B)):
        if B[i] < -0.7: break
        if ok[i, j] and nup[i, j] > UPT: xs.append(A[j]); ys.append(B[i]); src.append(0); break
xs, ys = np.array(xs), np.array(ys); w = np.ones(len(xs), bool)
for it in range(3):
    cf = np.polyfit(xs[w], ys[w], 2); r = np.abs(ys - np.polyval(cf, xs)); w = r <= max(np.percentile(r, 80), 0.02)
rep["lower_fit"] = dict(points=int(len(xs)), from_clay=int((np.array(src) == 0).sum()), resid_p50_p90=[round(float(np.percentile(r, 50)), 3), round(float(np.percentile(r, 90)), 3)],
                        coef=[float(c) for c in cf], b_at=[round(float(np.polyval(cf, a)), 3) for a in (-6.7, -6.5, -6.3, -6.1, -5.9)])
lower = np.polyval(cf, AA)
# 3 target
bandg = np.where(okb, band_s, np.nan)[None, :].repeat(len(B), 0)
T0 = (AA > A_LO) & (BB > lower) & np.isfinite(bandg) & (BB < np.nan_to_num(bandg, nan=-9) + OVER) & ((dep > DMIN) | (lab == 2)) & ok
if BANDFIT or int(E("SLANT", 0)):   # left end: slanted from the band end's lower corner down to the lower curve (+0.08 mm in a)
    T0 &= (AA - A_END) > E("SLANT_DX", 0.08) * (band_s[None, :].repeat(len(B), 0) - BB) / np.maximum(band_s[None, :].repeat(len(B), 0) - lower, 0.05)
T = T0 | (lab == 2)
cc, n = ndi.label(T); keepc = np.unique(cc[(lab == 2) & T]); keepc = keepc[keepc > 0]; T = np.isin(cc, keepc)
T = ndi.binary_fill_holes(T)
sd = ndi.gaussian_filter(f3.sdf(T) * (f3.PPM / PPM), SIG * PPM)          # f3.sdf divides by f3.PPM
rep["target_new_px_mm2"] = round(float(((sd < 0) & (lab == 0)).sum()) / PPM ** 2, 4)
if len(sys.argv) > 3:
    im = fgrid.shade(V, F, g, L, np.array(f3.PAL, float)); e = np.zeros(T.shape, bool); m = sd < 0; e[:, 1:] |= m[:, 1:] != m[:, :-1]; e[1:] |= m[1:] != m[:-1]
    im[e] = (0, 200, 0); im[(sd < 0) & (lab == 0)] = (0.5 * im[(sd < 0) & (lab == 0)] + 0.5 * np.array([255, 0, 255])).astype(np.uint8)
    for x, y, s_ in zip(xs, ys, src): cv2.circle(im, (int((x - A0) * PPM), int((B1 - y) * PPM)), 1, (255, 120, 0) if s_ == 0 else (0, 120, 255), -1)
    cv2.imwrite(sys.argv[3], fgrid.gridlines(im, g, 0.1)[..., ::-1], [1, 92])
if BANDFIT:
    slope = np.gradient(np.polyval(cfb, A), A); topb = np.polyval(cfb, A) + LASHW * np.sqrt(1 + slope ** 2)
    if int(E("TOPKEEP", 0)):   # r8l m4: keep the band's own top edge (the sculpted lid fin tapers into the corner); only its lower edge is made one smooth curve
        tb = np.full(len(A), np.nan)
        for j in range(len(A)):
            bk = np.flatnonzero((lab[:, j] == 1) & (B > -0.2))
            if len(bk): tb[j] = B[bk.min()]
        okt = np.isfinite(tb); tb[okt] = ndi.gaussian_filter1d(tb[okt], 0.02 * PPM); topb = np.where(okt, tb, -9.0)
    K = (AA >= A_END) & (AA <= A_KEEP + 0.03) & (BB >= np.polyval(cfb, AA)) & (BB <= topb[None, :])
    sdk = ndi.gaussian_filter(f3.sdf(K) * (f3.PPM / PPM), 0.015 * PPM)
    rep["band_top_at"] = [round(float(np.interp(a_, A, topb)), 3) for a_ in (-6.7, -6.5, -6.3, -6.1, -5.9, -5.8)]
# 4 cut
def sv_at(P): return fgrid.sample(sd, g, P, 9.0)
q = V - o; aV, bV, hV = q @ eu, q @ ev, q @ en; hm = fgrid.sample(np.where(ok, g["h"], -99.0), g, V, -99)
vm = np.flatnonzero((aV > A0 + 0.02) & (aV < A1 - 0.02) & (bV > B0 + 0.02) & (bV < B1 - 0.02) & (hV > hm - DZ - 0.1) & (np.linalg.norm(q, axis=1) < 16))
sv = np.full(len(V), np.nan); sv[vm] = sv_at(V[vm])
names = list(extra.keys()); fk = [k_ for k_ in names if len(extra[k_]) == len(F)]; arrs = [L] + [extra[k_] for k_ in fk]
V, F, arrs, ncut = f3.cut_split(V, F, sv, arrs, tmin=0.06); rep["cuts"] = int(ncut)
if BANDFIT:
    q = V - o; aV, bV, hV = q @ eu, q @ ev, q @ en; hm = fgrid.sample(np.where(ok, g["h"], -99.0), g, V, -99)
    vm = np.flatnonzero((aV > A0 + 0.02) & (aV < A_KEEP + 0.02) & (bV > B0 + 0.02) & (bV < B1 - 0.02) & (hV > hm - DZ - 0.1) & (np.linalg.norm(q, axis=1) < 16))
    sk = np.full(len(V), np.nan); sk[vm] = fgrid.sample(sdk, g, V[vm], 9.0)
    V, F, arrs, nc2 = f3.cut_split(V, F, sk, arrs, tmin=0.06); rep["cuts_band"] = int(nc2)
XTIP = os.environ.get("XTIP")   # r8l: "x,z" world position of the band's corner tip; the new white stays right of x_tip + XSLOPE * (z_tip - z) in WORLD x
if XTIP:                         # (the owner's front camera: deeper faces at the same face-frame a sit further out in world x and poked past the tip)
    xt, zt = [float(t) for t in XTIP.split(",")]; XS = E("XSLOPE", 0.5)
    sx = np.full(len(V), np.nan); q = V - o; aV, bV = q @ eu, q @ ev
    vm2 = np.flatnonzero((aV > A0 + 0.02) & (aV < A1 - 0.02) & (bV > B0 + 0.02) & (bV < B1 - 0.02) & (np.linalg.norm(q, axis=1) < 16))
    sx[vm2] = V[vm2, 0] - (xt + XS * np.maximum(zt - V[vm2, 2], 0))
    V, F, arrs, nc3 = f3.cut_split(V, F, sx, arrs, tmin=0.06); rep["cuts_x"] = int(nc3)
L = arrs[0].copy(); was = L.copy()
# 5 relabel
c = V[F].mean(1); qc = c - o; ac, bc, hc = qc @ eu, qc @ ev, qc @ en; hmc = fgrid.sample(np.where(ok, g["h"], -99.0), g, c, -99); Ar = f3.areas(V, F)
m = (ac > A0 + 0.02) & (ac < A1) & (bc > B0) & (bc < B1) & (hc > hmc - DZ) & (np.linalg.norm(qc, axis=1) < 16) & (L == 0) & (sv_at(c) < 0)
if BANDFIT:   # band remnant black under the new lower edge -> white; inside K: skin / white -> black (only a < A_KEEP)
    sT = sv_at(c); sKc = fgrid.sample(sdk, g, c, 9.0); base = (ac > A0 + 0.02) & (ac < A_KEEP) & (bc > -0.2) & (bc < B1) & (hc > hmc - DZ) & (np.linalg.norm(qc, axis=1) < 16)
    mw = base & (L == 1) & (sT < 0) & (sKc >= 0); mk = base & np.isin(L, [0, 2]) & (sKc < 0)
    m = m | mw; m &= ~mk
    rep["black_to_white_mm2"] = round(float(Ar[mw].sum()), 4); rep["to_black_mm2"] = {"skin": round(float(Ar[mk & (L == 0)].sum()), 4), "white": round(float(Ar[mk & (L == 2)].sum()), 4)}
    L[mk] = 1
if XTIP:
    m &= c[:, 0] > xt + XS * np.maximum(zt - c[:, 2], 0)
CREASE = E("CREASE", 0)
if CREASE > 0:   # r8l: the new white must stay inside the clay opening: flood from the eye's white through candidate faces, never across a fold > CREASE deg
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    win = (ac > A0 - 0.2) & (ac < A1 + 0.2) & (bc > B0 - 0.2) & (bc < B1 + 0.2) & (np.linalg.norm(qc, axis=1) < 16)
    seedf = win & (L == 2); idn = np.flatnonzero(m | seedf); Fn = F[idn]
    Nn = np.cross(V[Fn[:, 1]] - V[Fn[:, 0]], V[Fn[:, 2]] - V[Fn[:, 0]]); Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-30)
    Ek = np.sort(np.concatenate([Fn[:, [0, 1]], Fn[:, [1, 2]], Fn[:, [2, 0]]]), 1); fid_ = np.tile(np.arange(len(idn)), 3); key = Ek[:, 0] * (len(V) + 1) + Ek[:, 1]
    o_ = np.argsort(key, kind="stable"); ks = key[o_]; sm = np.flatnonzero(ks[1:] == ks[:-1]); fa, fb = fid_[o_][sm], fid_[o_][sm + 1]
    okE = (Nn[fa] * Nn[fb]).sum(1) > np.cos(np.radians(CREASE))
    G = coo_matrix((np.ones(okE.sum()), (fa[okE], fb[okE])), shape=(len(idn),) * 2)
    nc_, comp = connected_components(G, directed=False); good = np.zeros(nc_, bool); good[np.unique(comp[seedf[idn]])] = True
    reach = np.zeros(len(F), bool); reach[idn[good[comp]]] = True
    rep["crease_dropped_mm2"] = round(float(Ar[m & ~reach].sum()), 4); m &= reach
L[m] = 2; rep["skin_to_white_mm2"] = round(float(Ar[m & (was == 0)].sum()), 4); rep["faces"] = int(len(F))
out = {"v": V, "f": F.astype(np.int32), "l": L.astype(np.int16)}
for k_, arr in zip(fk, arrs[1:]): out[k_] = arr
for k_ in names:
    if k_ not in out: out[k_] = extra[k_]
np.savez(sys.argv[2], **out); json.dump(rep, open(sys.argv[2] + ".json", "w"), indent=1); print(json.dumps(rep, indent=1))
