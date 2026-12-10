"""A3 colour: figure_a3_geo.npz -> figure_a3_col.npz (v f l rgb parent kind protect), staff_a2c -> staff_a3_col.npz.
Labels: 0 skin (Matte Beige) 1 black 2 white (Pure White: coat + hair + brows) 3 gold (Yellow) 5 GEM (own class,
prints gold by default).
1 base labels = ssm s1_label.py method (alpha-expansion graph cut on Lab distance to prototypes measured on THIS
  texture, pairwise cheap on creases) with 5 classes (silver prototypes -> white); specks < 0.3 mm2 merged.
2 red components: border mostly skin (knuckles / socket remnants) -> skin; else GEM. Small gold blobs on skin -> skin.
3 EYES (RULES 4.9 Pixar): face frame from the two texture irises; hmap id grid 60 px/mm; opening = texture sclera+iris
  component (the painted/sculpted opening), smoothed; iris R 0.52 x opening height at the iris, same gaze shift both
  eyes, clipped by the lids; catchlight r 0.3 R at +0.42R/+0.42R (art: upper RIGHT as viewed, both eyes); upper lash
  0.48 mm band. Eye windows refined 2 levels (decal_refine.refine), conforming_cut.split per field, faces labelled by
  the MEAN vertex field (ssm r1b b1_fix). Old texture lash/iris paint within 0.9 mm outside the opening -> skin.
4 MOUTH: non-skin paint in the mouth box -> skin (no lipstick, no line: the art has none).
5 STAFF: plane conforming cut at t_gold (bottom tip gold) and at the collar ring bounds; labels by shape."""
import sys, json, time, math
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import maxflow
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap, decal_refine  # noqa: E402
from pipeline import conforming_cut as CC  # noqa: E402
t00 = time.time(); INFO = {}
SK, BK, WH, GD, GEM = 0, 1, 2, 3, 5


def log(*a):
    print(f"[{time.time() - t00:5.0f}s]", *a, flush=True)


def rgb2lab(rgb):
    c = rgb.astype(float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.c_[116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])]


def face_adj(F, nv):
    E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1)
    fi = np.tile(np.arange(len(F)), 3)
    key = E[:, 0] * (nv + 1) + E[:, 1]; o = np.argsort(key, kind="stable"); k = key[o]
    s = np.flatnonzero(k[1:] == k[:-1])
    return fi[o][s], fi[o][s + 1], E[o][s]


def normals_areas(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); a = np.linalg.norm(n, axis=1)
    return n / np.maximum(a, 1e-12)[:, None], a / 2


z = np.load("figure_a3_geo.npz")
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L0 = z["l"].astype(np.int64)
RGB = z["rgb"]; PAR = z["parent"].astype(np.int64); KIND = z["kind"].astype(np.int64)
n = len(F); nrm, area = normals_areas(V, F); c = V[F].mean(1)
# ------------------------------------------------------------------ 1 base labels (s1_label method)
lab = rgb2lab(RGB); LUMA = 0.5; feat = lab.copy(); feat[:, 0] *= LUMA
ROUGH2CLS = {0: SK, 1: BK, 2: WH, 3: GD, 4: WH, 5: 4}          # graph-cut classes 0..4 (4 = red)
K = 5; rng = np.random.default_rng(1); PROTO = {}
from scipy.cluster.vq import kmeans2  # noqa: E402
for rk, ck in ROUGH2CLS.items():
    idx = np.flatnonzero(L0 == rk)
    if len(idx) == 0:
        continue
    s = feat[rng.choice(idx, min(len(idx), 20000), replace=False)]
    cen, _ = kmeans2(s, 3, seed=1, minit="++")
    PROTO.setdefault(ck, []).append(cen)
U = np.zeros((n, K))
for k in range(K):
    P = np.vstack(PROTO[k]); U[:, k] = np.min(np.linalg.norm(feat[:, None] - P[None], axis=2), 1)
U = U * area[:, None]
fa, fb, ev = face_adj(F, len(V))
EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
lam = 5.0
wgt = lam * EL * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 25.0) ** 2))
lb = U.argmin(1)
energy = lambda q: U[np.arange(n), q].sum() + wgt[q[fa] != q[fb]].sum()  # noqa: E731
log("graph cut start E=%.0f" % energy(lb))
for it in range(3):
    changed = 0
    for a in range(K):
        li, lj = lb[fa], lb[fb]
        A = wgt * (li != lj); Bc = wgt * (li != a); Cc = wgt * (lj != a)
        lin = U[:, a] - U[np.arange(n), lb]
        np.add.at(lin, fa, Cc - A); np.add.at(lin, fb, -Cc)
        g = maxflow.Graph[float](n, len(fa)); g.add_nodes(n)
        g.add_edges(fa, fb, np.maximum(Bc + Cc - A, 0), np.zeros(len(fa)))
        g.add_grid_tedges(np.arange(n), np.maximum(lin, 0), np.maximum(-lin, 0)); g.maxflow()
        new = np.where(g.get_grid_segments(np.arange(n)), a, lb)
        changed += int((new != lb).sum()); lb = new
    log(f"pass {it + 1} E={energy(lb):.0f} changed {changed}")
    if not changed:
        break


def merge_specks(lb, thr=0.3, locked=None):
    for _ in range(6):
        same = lb[fa] == lb[fb]
        nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
        small = np.bincount(comp, weights=area, minlength=nc)[comp] < thr
        if locked is not None:
            small &= ~locked
        d = ~same; a_, b_ = fa[d], fb[d]
        rows = np.r_[comp[a_], comp[b_]]; nb = np.r_[lb[b_], lb[a_]]; ln = np.r_[EL[d], EL[d]]; k = small[np.r_[a_, b_]]
        M = coo_matrix((ln[k], (rows[k], nb[k])), shape=(nc, 8)).toarray()
        new = np.where(small & (M[comp].sum(1) > 0), M.argmax(1)[comp], lb)
        st = int((new != lb).sum()); lb = new
        if not st:
            break
    return lb


lb = merge_specks(lb)
# ------------------------------------------------------------------ 2 red -> gem / skin; gold blobs on skin -> skin
def comps(mask):
    m = mask[fa] & mask[fb]
    nc, comp = connected_components(coo_matrix((np.ones(m.sum()), (fa[m], fb[m])), shape=(n, n)), directed=False)
    comp = np.where(mask, comp, -1)
    return comp


def border_share(comp, cid, lab_):
    inn = comp == cid; e = inn[fa] != inn[fb]
    other = np.where(inn[fa[e]], lab_[fb[e]], lab_[fa[e]]); w = EL[e]
    return {int(k): float(w[other == k].sum() / max(w.sum(), 1e-9)) for k in np.unique(other)}


# eyes region (texture irises) first: red faces high on the front of the head
red = lb == 4
head_red = red & (c[:, 2] > 95) & (nrm[:, 1] < -0.2)
from scipy.cluster.vq import kmeans2 as km  # noqa: E402
cc = c[head_red]; kc, kl = km(cc[:, [0]], 2, seed=3, minit="++")
irisC = [cc[kl == i].mean(0) for i in range(2)]
irisC = sorted(irisC, key=lambda p: p[0])
log("texture irises", [np.round(p, 2).tolist() for p in irisC], "faces", np.bincount(kl).tolist())
comp = comps(red); gems = []; n_sk = 0
for cid in np.unique(comp[comp >= 0]):
    m = comp == cid; cm = c[m].mean(0)
    if min(np.linalg.norm(cm - p) for p in irisC) < 4.0:
        lb[m] = SK; continue                                         # eye paint: the design repaints it
    bs = border_share(comp, cid, lb)
    if bs.get(SK, 0) > 0.5:
        lb[m] = SK; n_sk += area[m].sum()
    else:
        lb[m] = GEM; gems.append(dict(area=round(float(area[m].sum()), 2), c=np.round(cm, 1).tolist(), border=bs))
INFO["gems"] = gems; INFO["red_to_skin_mm2"] = round(float(n_sk), 2)
log("gems", len(gems), "area %.2f mm2" % sum(g["area"] for g in gems), "red->skin %.2f" % n_sk)
gcomp = comps(lb == GD); g2s = 0
for cid in np.unique(gcomp[gcomp >= 0]):
    m = gcomp == cid; a_ = area[m].sum()
    if a_ < 3.0 and border_share(gcomp, cid, lb).get(SK, 0) > 0.6:
        lb[m] = SK; g2s += a_
INFO["gold_blobs_to_skin_mm2"] = round(float(g2s), 2); log("gold blobs on skin -> skin %.2f mm2" % g2s)
# ------------------------------------------------------------------ 3 EYES
pL, pR = irisC
o = 0.5 * (pL + pR); eu = (pR - pL) / np.linalg.norm(pR - pL)           # head roll + yaw from the two irises
near = (np.linalg.norm(c - o, axis=1) < 9) & (lb == SK) & (nrm[:, 1] < -0.3)
fn = nrm[near].mean(0); en = fn - (fn @ eu) * eu; en /= np.linalg.norm(en)
ev_ = np.cross(en, eu); ev_ /= np.linalg.norm(ev_)
if ev_[2] < 0:
    ev_ = -ev_
INFO["face_frame"] = dict(o=o.round(3).tolist(), right=eu.round(4).tolist(), normal=en.round(4).tolist(),
                          yaw_deg=round(math.degrees(math.atan2(-en[0], -en[1])), 2), roll_deg=round(math.degrees(math.asin(eu[2])), 2), up=ev_.round(4).tolist(), iod=round(float(np.linalg.norm(pR - pL)), 2))
log("face frame", INFO["face_frame"])
rel = c - o; fa_a, fa_b, fa_h = rel @ eu, rel @ ev_, rel @ en
PPM = 50; HALF = 17.0
for _pass in range(2):
    keep = (np.abs(fa_a) < HALF + 1) & (np.abs(fa_b) < HALF + 1) & (fa_h > -10)
    G = hmap.grid(V, F, keep, o, eu, ev_, en, ab=(0.0, 0.0), half=HALF, ppm=PPM)
    if _pass == 1:
        break
    # eye centres = centroid of the brown iris paint in each half (the red k-means clusters are off-centre)
    fidc = np.clip(G["fid"], 0, n - 1); hit = G["fid"] >= 0
    lq = rgb2lab(RGB[fidc].reshape(-1, 3)).reshape(fidc.shape + (3,))
    br = hit & (lq[..., 0] > 12) & (lq[..., 0] < 58) & (lq[..., 1] > 5) & (lq[..., 2] > 8) & (np.abs(G["b"]) < 6)
    P3 = G["P"]; cs = []
    for sgn in (-1, 1):
        mm = br & (np.sign(np.nan_to_num(G["a"])) == sgn)
        cs.append(np.nanmean(P3[mm], 0))
    pL, pR = cs
    o = 0.5 * (pL + pR); eu = (pR - pL) / np.linalg.norm(pR - pL)
    en = fn - (fn @ eu) * eu; en /= np.linalg.norm(en)
    ev_ = np.cross(en, eu); ev_ /= np.linalg.norm(ev_)
    if ev_[2] < 0:
        ev_ = -ev_
    rel = c - o; fa_a, fa_b, fa_h = rel @ eu, rel @ ev_, rel @ en
    INFO["face_frame"] = dict(o=o.round(3).tolist(), right=eu.round(4).tolist(), normal=en.round(4).tolist(),
                              yaw_deg=round(math.degrees(math.atan2(-en[0], -en[1])), 2), roll_deg=round(math.degrees(math.asin(eu[2])), 2),
                              up=ev_.round(4).tolist(), iod=round(float(np.linalg.norm(pR - pL)), 2), eye_centres="brown iris centroid")
    log("face frame (iris centroids)", INFO["face_frame"])
FID = G["fid"]; Ag, Bg = G["a"], G["b"]
Wp = G["W"]; jj, ii = np.meshgrid(np.arange(Wp), np.arange(Wp))
# linear a/b for every pixel (fit on the hit pixels)
ok = np.isfinite(Ag)
Xa = np.c_[jj[ok], ii[ok], np.ones(ok.sum())]
ca = np.linalg.lstsq(Xa, Ag[ok], rcond=None)[0]; cb = np.linalg.lstsq(Xa, Bg[ok], rcond=None)[0]
AA = ca[0] * jj + ca[1] * ii + ca[2]; BB = cb[0] * jj + cb[1] * ii + cb[2]
LBpx = np.where(FID >= 0, lb[np.clip(FID, 0, n - 1)], -1)
RGBpx = np.where(FID[..., None] >= 0, RGB[np.clip(FID, 0, n - 1)], 0)
labpx = rgb2lab(RGBpx.reshape(-1, 3)).reshape(Wp, Wp, 3)
L0px = np.where(FID >= 0, L0[np.clip(FID, 0, n - 1)], -1)        # rough texture class (0 skin 1 black 2 white 3 gold 4 silver 5 red)


def sdf(m):
    return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM


def disk(r):
    r = max(int(round(r * PPM)), 1); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return xx ** 2 + yy ** 2 <= r ** 2


eyes = {}
for nm, p in (("eye_L", pL), ("eye_R", pR)):
    pa, pb = (p - o) @ eu, (p - o) @ ev_
    win = (np.abs(AA - pa) < 7.5) & (np.abs(BB - pb) < 5.0)
    # opening = convex hull of the painted sclera (white) + brown iris ring around the texture iris; the dark pupil is
    # inside the hull, the black lash band lies on the hull's upper edge (the lid line)
    from skimage.morphology import convex_hull_image
    Lq, aq, bq = labpx[..., 0], labpx[..., 1], labpx[..., 2]
    for _ in range(4):                                             # recentre on the brown iris ring (local)
        mb_ = (Lq > 12) & (Lq < 50) & (aq > 7) & (bq > 10) & (np.hypot(AA - pa, BB - pb) < 4.0) & (FID >= 0)
        pa, pb = float(AA[mb_].mean()), float(BB[mb_].mean())
    near_i = np.hypot(AA - pa, BB - pb) < 6.6
    sclera = (Lq > 86) & (np.hypot(aq, bq) < 18) & (BB < pb + 3.0)
    brown = (Lq > 12) & (Lq < 58) & (aq > 5) & (bq > 8)
    m0 = ((near_i & sclera) | (brown & (np.hypot(AA - pa, BB - pb) < 3.3))) & (FID >= 0)
    m0 = ndi.binary_opening(m0, disk(0.08))
    lbl, nl = ndi.label(m0); sz = np.bincount(lbl.ravel()); sz[0] = 0
    m0 = np.isin(lbl, np.flatnonzero(sz > 0.15 * PPM ** 2))        # drop crumbs < 0.15 mm2
    op = convex_hull_image(m0)
    S = ndi.gaussian_filter(sdf(op), 0.20 * PPM)                   # smooth the outline (designed curve, no notches)
    op = S < 0
    cols = np.flatnonzero(op.any(0)); a_cols = AA[0, cols]
    top = np.array([BB[op[:, j], j].max() for j in cols]); bot = np.array([BB[op[:, j], j].min() for j in cols])
    # texture iris centre: red / brown pixels inside the opening
    irp = op & brown
    ia = float(AA[irp].mean()) if irp.sum() > 20 else float(AA[op].mean())
    eyes[nm] = dict(op=op, S=S, a_cols=a_cols, top=top, bot=bot, ia=ia, ca=float(0.5 * (a_cols.min() + a_cols.max())),
                    width=float(a_cols.max() - a_cols.min()), area=float(op.sum() / PPM ** 2))
from PIL import Image  # noqa: E402
dbg = RGBpx.astype(np.uint8).copy()
for e in eyes.values():
    edge = e["op"] ^ ndi.binary_erosion(e["op"]); dbg[edge] = (0, 255, 0)
Image.fromarray(dbg).save("renders/a3_dbg_eyegrid.png")
Image.fromarray((np.clip(L0px, 0, 5) * 40 + 40).astype(np.uint8)).save("renders/a3_dbg_eyegrid_l0.png")
shift = float(np.mean([e["ia"] - e["ca"] for e in eyes.values()]))   # same gaze both eyes
Wm = np.mean([e["width"] for e in eyes.values()])
INFO["eyes"] = {}
FIELDS = []
for nm, e in eyes.items():
    a_c = e["ca"] + shift
    k = int(np.argmin(np.abs(e["a_cols"] - a_c))); OH = float(e["top"][k] - e["bot"][k])
    R = 0.52 * OH; b_c = 0.5 * (e["top"][k] + e["bot"][k])
    catch = (a_c + 0.42 * R, b_c + 0.42 * R); rc = 0.3 * R
    # chord between the corners (lash only above it)
    j_in, j_out = 0, len(e["a_cols"]) - 1
    ca_ = (e["a_cols"][j_in], 0.5 * (e["top"][j_in] + e["bot"][j_in])); cb_ = (e["a_cols"][j_out], 0.5 * (e["top"][j_out] + e["bot"][j_out]))
    chord = ca_[1] + (cb_[1] - ca_[1]) * (AA - ca_[0]) / (cb_[0] - ca_[0])
    LASH = 0.48
    lash = (e["S"] > -0.02) & (e["S"] < LASH) & (BB > chord + 0.05) & (AA > e["a_cols"].min() - 0.15) & (AA < e["a_cols"].max() + 0.15)
    lash = ndi.binary_opening(lash, disk(0.12))
    S_lash = ndi.gaussian_filter(sdf(lash), 0.06 * PPM)
    S_iris = np.hypot(AA - a_c, BB - b_c) - R
    S_catch = np.hypot(AA - catch[0], BB - catch[1]) - rc
    FIELDS.append(dict(nm=nm, S_open=e["S"], S_lash=S_lash, S_iris=S_iris, S_catch=S_catch))
    INFO["eyes"][nm] = dict(opening_width=round(e["width"], 3), opening_height_at_iris=round(OH, 3), opening_area_mm2=round(e["area"], 2),
                           iris_r=round(R, 3), iris_c_ab=[round(a_c, 3), round(b_c, 3)], texture_iris_a=round(e["ia"], 3),
                           gaze_shift=round(shift, 3), catch_r=round(rc, 3), catch_side="upper right as viewed (art)",
                           lash_mm=LASH)
log("eyes", json.dumps(INFO["eyes"]))
np.save("a3_eye_masks.npy", np.stack([np.stack([f["S_open"] < 0, f["S_lash"] < 0]) for f in FIELDS]))
hm = np.where(np.isfinite(G["h"]), G["h"], -99.0)


def zone_v(P, S_any):
    hmv = hmap.sample(hm, G, P, -99.0); hP = (P - o) @ en
    return (hP > hmv - 0.35) & (hmap.sample(S_any, G, P, 9.0) < 1.2)


# refine 2 levels in the eye windows
S_win = np.minimum(FIELDS[0]["S_open"], FIELDS[1]["S_open"])
for lev in range(2):
    cF = V[F].mean(1); sel = zone_v(cF, S_win)
    pidx = np.arange(len(F))
    V, F, lb, pidx = decal_refine.refine(V, F, lb, pidx, sel)
    V = np.asarray(V, float); F = np.asarray(F, np.int64)
    RGB, PAR, KIND = RGB[pidx], PAR[pidx], KIND[pidx]
    log(f"refine level {lev + 1}: {len(F)} faces (sel {sel.sum()})")
for key in ("S_open", "S_lash", "S_iris", "S_catch"):
    Smin = np.minimum(np.where(FIELDS[0]["S_open"] < 1.2, FIELDS[0][key], 9.0), np.where(FIELDS[1]["S_open"] < 1.2, FIELDS[1][key], 9.0)) \
        if key in ("S_iris", "S_catch") else np.minimum(FIELDS[0][key], FIELDS[1][key])
    if key in ("S_iris", "S_catch"):                                   # cut only inside the openings
        Smin = np.where(np.minimum(FIELDS[0]["S_open"], FIELDS[1]["S_open"]) < 0.05, Smin, np.nan)
    vm = zone_v(V, S_win); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(np.nan_to_num(Smin, nan=9.0), G, V[vm], 9.0)
    if key in ("S_iris", "S_catch"):
        inside = hmap.sample(np.minimum(FIELDS[0]["S_open"], FIELDS[1]["S_open"]), G, V, 9.0) < 0.05
        sv[~inside] = np.nan
    pid = np.arange(len(F))
    V, F, arrs, ncut = CC.split(V, F, sv, [lb, RGB, PAR, KIND, pid])
    lb, RGB, PAR, KIND, pid = arrs
    log(f"cut {key}: {ncut} faces cut -> {len(F)}")
# label by mean vertex field
vm = zone_v(V, S_win)
def vfield(img):
    s = np.full(len(V), 9.0); s[vm] = hmap.sample(img, G, V[vm], 9.0); return s[F].mean(1)
S_open = vfield(np.minimum(FIELDS[0]["S_open"], FIELDS[1]["S_open"]))
S_lash = vfield(np.minimum(FIELDS[0]["S_lash"], FIELDS[1]["S_lash"]))
S_iris = vfield(np.minimum(FIELDS[0]["S_iris"], FIELDS[1]["S_iris"]))
S_catch = vfield(np.minimum(FIELDS[0]["S_catch"], FIELDS[1]["S_catch"]))
fz = vm[F].all(1)
ring = fz & (S_open >= 0) & (S_lash >= 0) & (((S_open < 0.9) & np.isin(lb, [WH, GEM, GD, 4])) | ((S_open < 2.6) & np.isin(lb, [BK, GEM, GD, 4])))   # old texture lash spikes -> skin
lb[ring] = SK
inside = fz & (S_open < 0)
lb[inside] = WH
lb[inside & (S_iris < 0)] = BK
lb[inside & (S_catch < 0)] = WH
lb[fz & (S_open >= 0) & (S_lash < 0)] = BK
PROT = np.zeros(len(F), bool); PROT[fz & ((S_open < 0) | (S_lash < 0))] = True
INFO["eye_faces"] = int(PROT.sum()); INFO["eye_ring_to_skin"] = int(ring.sum())
# ------------------------------------------------------------------ 4 MOUTH: no paint in the mouth box
cF = V[F].mean(1); rel = cF - o; ma, mb, mh = rel @ eu, rel @ ev_, rel @ en
iod = INFO["face_frame"]["iod"]
mouth = (np.abs(ma) < 0.45 * iod) & (mb < -0.55 * iod) & (mb > -1.25 * iod) & (mh > -4) & (lb != SK) & (lb != WH)
INFO["mouth_to_skin_faces"] = int(mouth.sum()); lb[mouth] = SK
np.savez("figure_a3_col.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB,
         parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
nrm2, area2 = normals_areas(V, F)
E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(E, axis=0, return_counts=True)
INFO["figure"] = dict(faces=int(len(F)), edges_not2=int((cnt != 2).sum()),
                      area_mm2={nm: round(float(area2[lb == k].sum()), 1) for k, nm in ((0, "skin"), (1, "black"), (2, "white"), (3, "gold"), (5, "gem"))},
                      other_labels=np.unique(lb[~np.isin(lb, [0, 1, 2, 3, 5])]).tolist())
log("figure", INFO["figure"])
# ------------------------------------------------------------------ 5 STAFF
s = np.load("staff_a2c.npz"); SV = s["v"].astype(float); SF = s["f"].astype(np.int64); SL = s["l"].astype(np.int64)
SK_ = s["kind"].astype(np.int64)
GJ = json.load(open("a2c_frame.json")); m_, d_ = np.array(GJ["m"]), np.array(GJ["d"])
tv = (SV - m_) @ d_; rv_ = np.linalg.norm((SV - m_) - np.outer(tv, d_), axis=1)
t_gold = GJ["t_gold"]
sc = SV[SF].mean(1); tf = (sc - m_) @ d_
stat = {}
for kk in np.unique(SK_):
    mm = SK_ == kk; stat[int(kk)] = dict(n=int(mm.sum()), t=[round(float(tf[mm].min()), 1), round(float(tf[mm].max()), 1)],
                                         labels={int(q): int((SL[mm] == q).sum()) for q in np.unique(SL[mm])})
INFO["staff_kinds_before"] = stat
# plane cut at t_gold on the rod (vertices near the axis only)
sv = np.where(rv_ < 3.0, tv - t_gold, np.nan)
spid = np.arange(len(SF))
SV, SF, arrs, nc1 = CC.split(SV, SF, sv, [SL, SK_, spid]); SL, SK_, spid = arrs
SRGB = s["rgb"][spid]; SPAR = s["parent"][spid]
sc = SV[SF].mean(1); tf = (sc - m_) @ d_; rf = np.linalg.norm((sc - m_) - np.outer(tf, d_), axis=1)
SL[(tf < t_gold) & (rf < 3.0)] = GD
SL[(SK_ == 7) & (tf >= t_gold)] = 5          # rod red
SL[SL == 0] = 5                               # 3 stray skin faces -> red
np.savez("staff_a3_col.npz", v=SV.astype(np.float32), f=SF.astype(np.int32), l=SL.astype(np.int16), rgb=SRGB, parent=SPAR, kind=SK_.astype(np.int8))
sn, sa = normals_areas(SV, SF)
INFO["staff"] = dict(faces=int(len(SF)), plane_cut_faces=int(nc1), area_mm2={"red": round(float(sa[SL == 5].sum()), 1), "gold": round(float(sa[SL == GD].sum()), 1)})
log("staff", INFO["staff"])
json.dump(INFO, open("a3_color.json", "w"), indent=1, default=lambda q: q.tolist() if hasattr(q, "tolist") else str(q))
log("done")
