"""r1c c4 (row 5, C5): crease cuts of the TEMPLE hairline (skin | hair, face yaw +-50) and the CROWN edge on hair
(gold | hair, face yaw 0 / +-55 / +-110), copy of color_r1b/h1_hairline.py (m8_hairline method) made generic:
per view a head-frame grid rotated about the up axis; markers = hair core (big black pieces > 300 mm2, > BAND inside)
and the other label's core (> BAND inside); watershed of the crease map (concavity of the 0.04 mm-smoothed height)
between them; Gaussian SIG; conforming cut only on faces of the two labels in the band where BOTH cores lie within
1.5 mm (so the feather eye, brows, tilak, eyes and protected faces never move), facing the view (n.en > 0.35).
in work/c3.npz -> work/c4.npz"""
import sys, os, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r, meshops
from scipy import ndimage as ndi
from skimage.segmentation import watershed
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image
SIG = float(os.environ.get("SIG", 0.10)); PPM = 40
JOBS = [("temple", r.SKIN, 50, (0.0, 7.0), 9.0, 0.7, 3.0), ("temple", r.SKIN, -50, (0.0, 7.0), 9.0, 0.7, 3.0),
        ("crown", r.GOLD, 0, (0.0, 15.0), 13.0, 0.5, 6.0), ("crown", r.GOLD, 55, (0.0, 15.0), 13.0, 0.5, 6.0),
        ("crown", r.GOLD, -55, (0.0, 15.0), 13.0, 0.5, 6.0), ("crown", r.GOLD, 110, (0.0, 15.0), 13.0, 0.5, 6.0),
        ("crown", r.GOLD, -110, (0.0, 15.0), 13.0, 0.5, 6.0)]
# r1c try 1 ran the crown views too: the watershed flooded hair strands next to the crown with the gold basin (gold
# specks on the hair at yaw 0 / +-55; hair -> gold 31 mm2, gold -> hair 17.6 mm2) = worse than r1b's edge: crown OFF
# unless CROWN=1.
if os.environ.get("CROWN", "0") != "1": JOBS = [j for j in JOBS if j[0] != "crown"]
z, V, F, L = r.load(r.WB / "c3.npz")
info = {}; dbg = []
for nm, LAB, yaw, ab, half, BAND, bmin in JOBS:
    V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); n = len(F)
    c = V[F].mean(1); A = r.job.areas(V, F)
    th = np.radians(yaw); en = np.cos(th) * r.EN + np.sin(th) * r.EU; eu = np.cos(th) * r.EU - np.sin(th) * r.EN; ev = r.EV
    q = c - r.O; a, b, hh = q @ eu, q @ ev, q @ en
    fa, fb, _ = meshops.face_adjacency(F, len(V))
    bk = L == r.BLACK; s_ = bk[fa] & bk[fb]
    nc, cp = connected_components(coo_matrix((np.ones(s_.sum()), (fa[s_], fb[s_])), shape=(n, n)), directed=False)
    hairf = bk & (np.bincount(cp, A * bk, nc)[cp] > 300)
    P = z["protect"].astype(bool) if "protect" in z else np.zeros(n, bool)
    keep = (np.abs(a - ab[0]) < half + 2) & (np.abs(b - ab[1]) < half + 2) & (hh > -10)
    g = r.hmap.grid(V, F, keep, r.O, eu, ev, en, ab=ab, half=half, ppm=PPM)
    fid = g["fid"]; ok = fid >= 0; fi = np.maximum(fid, 0)
    Nf = r.fnorm(V, F)
    face_ok = ok & ((Nf[fi] @ en) > 0.35)
    hair = ok & hairf[fi]; oth = ok & (L[fi] == LAB)
    dh = ndi.distance_transform_edt(hair) / PPM; do = ndi.distance_transform_edt(oth) / PPM
    Hf = np.where(ok, g["h"], np.nanmedian(g["h"][ok]))
    mk = np.zeros(ok.shape, np.int32); mk[hair & (dh > BAND)] = 1; mk[oth & (do > BAND)] = 2; mk[~face_ok] = 0
    Hs = ndi.gaussian_filter(Hf, 0.04 * PPM)
    cr = ndi.gaussian_filter(np.clip(-ndi.laplace(Hs) * PPM, 0, 20), 1.5)
    ws = watershed(cr, mk, mask=face_ok)
    both = ndi.binary_dilation(mk == 1, iterations=int(1.5 * PPM)) & ndi.binary_dilation(mk == 2, iterations=int(1.5 * PPM))
    band_px = face_ok & (mk == 0) & both
    tgt = np.where(band_px, ws == 1, hair).astype(float)
    gS = ndi.gaussian_filter(tgt, SIG * PPM); S = r.sdf(gS > 0.5, PPM)
    near = np.zeros(n, bool); near[np.unique(fid[band_px])] = True
    allow = near & (hairf | (L == LAB)) & ~P & ((Nf @ en) > 0.35) & (b > bmin)
    if allow.sum() < 10:
        info[f"{nm}{yaw:+d}"] = "nothing"; continue
    vx = np.zeros(len(V), bool); vx[F[allow].ravel()] = True
    z, fm, allow2, ncut = r.design_cut(z, S, g, allow, vx)
    L2 = z["l"].astype(np.int64); V2 = z["v"].astype(float); F2 = z["f"].astype(np.int64); A2 = r.job.areas(V2, F2)
    toh = allow2 & np.isfinite(fm) & (fm < 0) & (L2 == LAB); too = allow2 & np.isfinite(fm) & (fm > 0) & (L2 == r.BLACK)
    L2[toh] = r.BLACK; L2[too] = LAB; z["l"] = L2.astype(np.uint8)
    info[f"{nm}{yaw:+d}"] = {"cut": ncut, "to_hair_mm2": round(float(A2[toh].sum()), 3), "to_other_mm2": round(float(A2[too].sum()), 3),
                             "band_mm2_2d": round(float(band_px.sum()) / PPM ** 2, 2)}
    print(nm, yaw, info[f"{nm}{yaw:+d}"], flush=True)
    img = np.zeros(ok.shape + (3,), np.uint8); img[..., 0] = (np.clip(cr / max(np.percentile(cr[ok], 99), 1e-6), 0, 1) * 255).astype(np.uint8)
    img[mk == 1, 2] = 200; img[mk == 2, 1] = 120
    e = (gS > 0.5) ^ ndi.binary_erosion(gS > 0.5, iterations=2); img[e & band_px] = (255, 255, 255)
    dbg.append(np.asarray(Image.fromarray(img).resize((480, 480))))
Image.fromarray(np.concatenate(dbg, 1)).save(r.CK / "c4_crease.png")
info["faces"] = int(len(z["f"]))
np.savez(r.WB / "c4.npz", **z); json.dump(info, open(r.WB / "c4.json", "w"), indent=1); print(json.dumps(info))
