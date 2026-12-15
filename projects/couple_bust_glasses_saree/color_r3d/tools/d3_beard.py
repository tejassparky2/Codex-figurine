"""r3d item 3 (owner circles: cheeks + mouth, "so many uncolored edges"): the groom's beard / moustache edge on the CLAY.
The sculpted beard is strand-textured; the cheek and lip skin are smooth.  Three ortho rasters of the lower face (face
frame turned about its up axis by -55 / 0 / +55 deg, glasses hidden), PPM 40:
  rough = Gaussian(|DoG 0.03/0.12 mm of the height|, 0.25 mm); beard clay = rough > TK x geometric mean of the median roughness on painted black and on skin (per view),
  opened/closed 0.25 mm, holes filled, only pieces touching the painted beard, signed distance smoothed (SIG).
Faces (centroid projected, within DTOL of the visible surface, facing the view cos > 0.35, best-facing view decides):
  skin on beard clay -> black (skin gaps, missing strands);
  black off the beard clay within BAND mm of the old boundary -> skin, except near the teeth / mouth slit (MOUTH mm
  from any white face) and the glasses.
Then skin islands < ISL mm2 enclosed by black inside the beard balls -> black.
usage: d3_beard.py IN.npz FRAMES.json GLASSES.npy OUT.npz"""
import sys, os, json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from PIL import Image
from skimage.filters import threshold_otsu
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "projects/couple_gown_sherwani/color_r6"))
from face_trace import _ortho_raster  # noqa: E402
import r6  # noqa: E402
E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
PPM, SIG, DTOL, BAND, MOUTH, ISL, TK = 40, E("SIG", 0.2), E("DTOL", 0.5), E("BAND", 1.5), E("MOUTH", 1.0), E("ISL", 0.6), E("TK", 1.0)
z = dict(np.load(sys.argv[1])); fr = json.load(open(sys.argv[2]))["groom"]; gl = np.load(sys.argv[3]).astype(bool)
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); C = V[F].mean(1)
Nf, A = r6.normals(V, F)
o, R, U, N = (np.asarray(fr[k], float) for k in ("origin", "right", "up", "normal"))
q = C - o
zone = ~gl & (q @ U < -3.5) & (q @ U > -24) & (np.abs(q @ R) < 17)
fids = np.flatnonzero(zone)
# black faces near the old boundary (band) and the mouth guard
blk = L == 1
fa, fb = r6.adjacency(F)
bd = (L[fa] != L[fb]) & (np.isin(L[fa], [0, 1]) & np.isin(L[fb], [0, 1])) & zone[fa] & zone[fb]
bpts = C[np.r_[fa[bd], fb[bd]]]
dband, _ = cKDTree(bpts).query(C[fids], distance_upper_bound=BAND)
nearb = np.zeros(len(F), bool); nearb[fids] = np.isfinite(dband)
wh = np.flatnonzero((L == 2) & zone)
mouth = np.zeros(len(F), bool)
if len(wh):
    dm, _ = cKDTree(C[wh]).query(C[fids], distance_upper_bound=MOUTH); mouth[fids] = np.isfinite(dm)
vote_b = np.full(len(F), -1.0); best = np.full(len(F), -1.0); info = {}; pics = []
for ang in (-55.0, 0.0, 55.0):
    a = np.radians(ang)
    Nv = np.cos(a) * N - np.sin(a) * R; Rv = np.cos(a) * R + np.sin(a) * N
    cen = o - 12.5 * U - 0.0 * R
    hu, hv = 15.0, 10.0
    hm, ids = _ortho_raster(V, F[fids], cen, Rv, U, Nv, hu, hv, PPM); ok = ids >= 0
    _, ind = ndi.distance_transform_edt(~ok, return_indices=True)
    hmf = np.where(ok, hm, hm[ind[0], ind[1]])
    dog = ndi.gaussian_filter(hmf, 0.03 * PPM) - ndi.gaussian_filter(hmf, 0.12 * PPM)
    fidm = np.where(ok, fids[np.maximum(ids, 0)], -1)
    lab = np.where(ok, L[np.maximum(fidm, 0)], -1)
    # facing pixels only (grazing ones and occlusion steps are rough by slope, not by strands)
    gy, gx = np.gradient(ndi.gaussian_filter(hmf, 0.05 * PPM)); steep = np.hypot(gx, gy) * PPM > 1.5
    fac = ok & ((Nf[np.maximum(fidm, 0)] @ Nv) > 0.35) & ~ndi.binary_dilation(steep, iterations=int(0.15 * PPM))
    rough = ndi.gaussian_filter(np.where(fac, np.abs(dog), 0.0), 0.25 * PPM) / np.maximum(ndi.gaussian_filter(fac.astype(float), 0.25 * PPM), 0.2)
    core = ndi.binary_erosion(fac, iterations=int(0.4 * PPM))
    rb, rs = np.median(rough[core & (lab == 1)]), np.median(rough[core & (lab == 0)])
    thr = TK * float(np.sqrt(rb * rs))
    m = fac & (rough > thr)
    st = ndi.generate_binary_structure(2, 1); r_ = max(1, int(0.25 * PPM)); rc = max(1, int(E("CLR", 0.25) * PPM))
    m = ndi.binary_closing(ndi.binary_opening(m, st, iterations=r_), st, iterations=rc)
    hl, nh = ndi.label(~m)
    if nh:
        ha = ndi.sum(np.ones_like(hl), hl, range(1, nh + 1)) / PPM ** 2
        m |= np.isin(hl, 1 + np.flatnonzero(ha < E("HOLE", 1.0)))
    lb, n = ndi.label(m)
    if n:
        tb = np.unique(lb[m & (lab == 1)]); m = np.isin(lb, tb[tb > 0])
    sd = ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)
    m = (ndi.gaussian_filter(sd.astype(float), SIG * PPM) <= 0) & ok
    # faces by centroid projection
    qq = C[fids] - cen
    pj = np.clip(((qq @ Rv + hu) * PPM).astype(int), 0, ids.shape[1] - 1); pi = np.clip(((hv - qq @ U) * PPM).astype(int), 0, ids.shape[0] - 1)
    dep = qq @ Nv; cs = Nf[fids] @ Nv
    vis = ok[pi, pj] & (dep > hm[pi, pj] - DTOL) & (cs > 0.35)
    upd = vis & (cs > best[fids])
    best[fids[upd]] = cs[upd]; vote_b[fids[upd]] = m[pi[upd], pj[upd]].astype(float)
    info[f"view{ang:+.0f}"] = {"thr": round(float(thr), 5), "med_black": round(float(rb), 5), "med_skin": round(float(rs), 5), "beard_mm2_px": round(float(m.sum() / PPM ** 2), 1)}
    vv = np.full(lab.shape + (3,), 200, np.uint8); vv[lab == 0] = (230, 186, 168); vv[lab == 1] = (25, 25, 25); vv[lab == 2] = (250, 250, 250)
    vm = vv.copy(); vm[m & (lab == 0)] = (255, 0, 0); vm[~m & (lab == 1) & fac] = (0, 120, 255)
    rr = np.clip(rough / (3 * thr) * 255, 0, 255).astype(np.uint8)
    pics.append(np.concatenate([np.stack([rr] * 3, -1), vm], 1))
L0 = L.copy()
nose = (q @ U > -8.3) & (np.abs(q @ R) < 4.8)          # nostril wings are rough clay too, never beard
if len(wh):   # lower lip box: below the teeth, between the teeth ends (its crease to the chin beard is rough, not beard)
    tu, tr = q[wh] @ U, q[wh] @ R
    lip = (q @ U < np.percentile(tu, 5)) & (q @ U > np.percentile(tu, 5) - E("LIPH", 3.0)) & \
          (q @ R > np.percentile(tr, 1) - 0.3) & (q @ R < np.percentile(tr, 99) + 0.3)
    ulip = (q @ U > np.percentile(tu, 95)) & (q @ U < np.percentile(tu, 95) + E("ULIPH", 1.6)) & \
           (q @ R > np.percentile(tr, 1) - 1.5) & (q @ R < np.percentile(tr, 99) + 1.5)   # upper lip: csmooth only
    nose |= lip | ulip
    print(f"  teeth qU {tu.min():.2f}..{tu.max():.2f} qR {tr.min():.2f}..{tr.max():.2f}")
tob = (vote_b == 1) & (L == 0) & zone & nearb & ~mouth & ~nose
tos = (vote_b == 0) & (L == 1) & zone & nearb & ~mouth & (E("TOS", 0) > 0)   # off by default: the owner asked for MORE beard, not less
L[tob] = 1; L[tos] = 0
# skin islands enclosed by black in the beard area
reg = zone & ((q @ U) < -6)
L2 = r6.clean_specks(V, F, L, reg, [0], ISL, keep=gl | z["cap"].astype(bool), log=print)
isl = (L2 != L); L = L2
info.update(skin_to_black_mm2=round(float(A[tob].sum()), 3), black_to_skin_mm2=round(float(A[tos].sum()), 3),
            islands_mm2=round(float(A[isl].sum()), 3))
z["l"] = L.astype(z["l"].dtype); np.savez(sys.argv[4], **z)
Image.fromarray(np.concatenate(pics, 0)).save(sys.argv[4].replace(".npz", "_beard.png"))
json.dump(info, open(sys.argv[4] + ".json", "w"), indent=1); print(json.dumps(info))
