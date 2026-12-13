"""r1b h1 (C5, forehead hairline only): m8_hairline method in the head-frame front grid (centre (0, 9), half 9,
50 px/mm): markers = hair core (big black components, > BAND mm inside, or raised > RAISE above a 1 mm mean) and skin
core (> BAND mm inside skin, not raised); watershed of the crease map (concavity of the 0.04 mm-smoothed height)
between them = the foot of the hair mass; Gaussian SIG; conforming cut on skin/black faces between the markers
(not brows, not protected: tilak/eyes).  in work/f1.npz -> work/h1.npz"""
import sys, os, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r, meshops
from scipy import ndimage as ndi
from skimage.segmentation import watershed
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image
BAND = float(os.environ.get("BAND", 0.9)); RAISE = float(os.environ.get("RAISE", 0.12)); SIG = float(os.environ.get("SIG", 0.10)); PPM = 50
z, V, F, L = r.load(r.WB / "f1.npz"); n = len(F); c = V[F].mean(1); a, b, hh = r.abh(c); A = r.job.areas(V, F)
fa, fb, _ = meshops.face_adjacency(F, len(V))
bk = L == r.BLACK; s_ = bk[fa] & bk[fb]
nc, cp = connected_components(coo_matrix((np.ones(s_.sum()), (fa[s_], fb[s_])), shape=(n, n)), directed=False)
hairf = bk & (np.bincount(cp, A * bk, nc)[cp] > 300)
P = z["protect"].astype(bool) if "protect" in z else np.zeros(n, bool)
keep = (np.abs(a) < 16) & (b > -2) & (b < 22) & (hh > -8)
g = r.hmap.grid(V, F, keep, r.O, r.EU, r.EV, r.EN, ab=(0.0, 9.0), half=9.0, ppm=PPM)
fid = g["fid"]; ok = fid >= 0; fi = np.maximum(fid, 0)
Nf = r.fnorm(V, F)
face_ok = ok & ((Nf[fi] @ r.EN) > 0.35)
hair = ok & hairf[fi]; skin = ok & (L[fi] == r.SKIN)
dh = ndi.distance_transform_edt(hair) / PPM; ds = ndi.distance_transform_edt(skin) / PPM
Hf = np.where(ok, g["h"], np.nanmedian(g["h"][ok]))
wgt = ndi.gaussian_filter(ok.astype(float), 1.0 * PPM)
rel = Hf - ndi.gaussian_filter(np.where(ok, Hf, 0), 1.0 * PPM) / np.maximum(wgt, 1e-6)
raised = ok & (rel > RAISE)
mk = np.zeros(ok.shape, np.int32)
mk[hair & ((dh > BAND) | (raised & (dh > 0.15)))] = 1; mk[skin & (ds > BAND) & ~raised] = 2; mk[~face_ok] = 0
Hs = ndi.gaussian_filter(Hf, 0.04 * PPM)
cr = -ndi.laplace(Hs) * PPM          # concavity (valley) > 0
cr = ndi.gaussian_filter(np.clip(cr, 0, 20), 1.5)
ws = watershed(cr, mk, mask=face_ok)
tgt = np.where(face_ok, (ws == 1), hair).astype(float)
gS = ndi.gaussian_filter(tgt, SIG * PPM)
S = r.sdf(gS > 0.5, PPM)
band_px = face_ok & (mk == 0)
near = np.zeros(n, bool); near[np.unique(fid[band_px & ok])] = True
allow = near & np.isin(L, [r.SKIN, r.BLACK]) & (hairf | (L == r.SKIN)) & ~P & ((Nf @ r.EN) > 0.35) & (b > 6.5)
vx = np.zeros(len(V), bool); vx[F[allow].ravel()] = True
z, fm, allow2, ncut = r.design_cut(z, S, g, allow, vx)
L2 = z["l"].astype(np.int64); V2 = z["v"].astype(float); F2 = z["f"].astype(np.int64); A2 = r.job.areas(V2, F2)
tob = allow2 & np.isfinite(fm) & (fm < 0) & (L2 == r.SKIN); tos = allow2 & np.isfinite(fm) & (fm > 0) & (L2 == r.BLACK)
L2[tob] = r.BLACK; L2[tos] = r.SKIN; z["l"] = L2.astype(np.uint8)
info = {"cut_faces": ncut, "faces": int(len(F2)), "skin_to_black_mm2": round(float(A2[tob].sum()), 3), "black_to_skin_mm2": round(float(A2[tos].sum()), 3),
        "moved_px_mm2": round(float(((gS > 0.5) != hair)[band_px].sum()) / PPM ** 2, 3)}
img = np.zeros(ok.shape + (3,), np.uint8); img[..., 0] = (np.clip(cr / np.percentile(cr[ok], 99), 0, 1) * 255).astype(np.uint8)
img[mk == 1, 2] = 200; img[mk == 2, 1] = 120
e = (gS > 0.5) ^ ndi.binary_erosion(gS > 0.5, iterations=2); img[e] = (255, 255, 255)
Image.fromarray(img).save(r.CK / "h1_hairline.png")
np.savez(r.WB / "h1.npz", **z); json.dump(info, open(r.WB / "h1.json", "w"), indent=1); print(info)
