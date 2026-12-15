"""r1d d2 BROW TAIL (fix row 2): the brow on the SIDE (-1: a<0, seen at view yaw +60 / +90; +1: a>0, yaw -60 / -90) has skin strands between black
strands at its outer third.  Work in a grid ROTATED about the head's up axis by PHI deg (camera looking straight at
the tail, so the temple faces are not grazing): brow paint B0 (the black brow component) + its sculpted pad (high-pass
relief > PAD mm within 0.4 mm of B0), closed CLOSE mm, opened OPEN mm, Gaussian 0.12 mm -> one smooth shape.  Only
the outer TAILF of the brow length changes (the accepted inner pad stays).  Conforming cut along the design SDF.
in d1b.npz -> d2.npz"""
import sys, os, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image
E = lambda k, d: float(os.environ.get(k, d))  # noqa
SGN = int(E("SIDE", -1)); PHI, PPM, CLOSE, OPEN, PAD, TAILF = E("PHI", 55), 60, E("CLOSE", 0.35), E("OPEN", 0.12), E("PAD", 0.08), E("TAILF", 0.5)
src, dst = sys.argv[1], sys.argv[2]
z, V, F, L = r.load(src)
c = V[F].mean(1); a, b, hh = r.abh(c)
import meshops
fa, fb, _ = meshops.face_adjacency(F, len(V))
sa = SGN * a
cand = (L == r.BLACK) & (sa > 1.5) & (sa < 11) & (b > 0.8) & (b < 7.5) & (hh > -7)
s_ = cand[fa] & cand[fb]
nc, cp = connected_components(coo_matrix((np.ones(s_.sum()), (fa[s_], fb[s_])), shape=(len(F),) * 2), directed=False)
Af = r.job.areas(V, F)
ca = np.bincount(cp, weights=Af * cand, minlength=nc); ca[cp[~cand]] = 0
bid = int(np.argmax(np.where(np.bincount(cp, weights=cand.astype(float), minlength=nc) > 0, ca, -1)))
brow = cand & (cp == bid)
bk_ = L == r.BLACK; s2_ = bk_[fa] & bk_[fb]
nc2, cp2 = connected_components(coo_matrix((np.ones(s2_.sum()), (fa[s2_], fb[s2_])), shape=(len(F),) * 2), directed=False)
hairf = bk_ & (np.bincount(cp2, weights=Af * bk_, minlength=nc2)[cp2] > 300)
info = {"brow_mm2_before": round(float(Af[brow].sum()), 2), "a_range": [round(float(a[brow].min()), 2), round(float(a[brow].max()), 2)]}
ph = np.radians(PHI) * (-SGN)
nrm = np.cos(ph) * r.EN - np.sin(ph) * r.EU; rgt = np.cos(ph) * r.EU + np.sin(ph) * r.EN
hd = {"origin": r.O, "right": rgt, "up": r.EV, "normal": nrm}
q = c - r.O; a2, b2, h2 = q @ rgt, q @ r.EV, q @ nrm
smin = sa[brow].min(); smax = sa[brow].max(); scut = smin + (1 - TAILF) * (smax - smin)   # outer part: SGN*a > scut
tail = brow & (sa > scut)
ctr = (float(np.median(a2[tail])), float(np.median(b2[tail])))
keep = (np.abs(a2 - ctr[0]) < 9) & (np.abs(b2 - ctr[1]) < 9) & (h2 > np.median(h2[tail]) - 6)
rr = r.RL.relief(V, F, ctr, 6.0, PPM, rad=1.2, ball=6.0, keep=keep, h=hd)
g = rr["g"]; fid = g["fid"]; ok = fid >= 0
rel = np.nan_to_num(rr["rel"], nan=0); hp = rel - ndi.gaussian_filter(rel, 0.8 * PPM)
Bimg = ok & brow[np.maximum(fid, 0)]
Limg = np.where(ok, L[np.maximum(fid, 0)], -1)
hairimg = ok & hairf[np.maximum(fid, 0)]
Aimg = np.where(ok, sa[np.maximum(fid, 0)], np.nan)
tailz = ok & (np.nan_to_num(Aimg, nan=-99) > scut - 0.3) & ~hairimg
Bk = (Limg == r.BLACK) & ~hairimg
lbk, _ = ndi.label(Bk); tk = np.unique(lbk[ndi.binary_dilation(Bimg, iterations=3)]); Bk = np.isin(lbk, tk[tk > 0])   # black pieces of THIS brow (not the lash / iris)
near = ndi.binary_dilation(Bk, iterations=int(0.6 * PPM))
pad0 = (hp > PAD)
pad = near & pad0 & np.isin(Limg, [r.SKIN, r.BLACK])
lab, k = ndi.label(pad); ov = ndi.sum(Bk, lab, range(1, k + 1)); sz = ndi.sum(pad, lab, range(1, k + 1))
pad = np.isin(lab, 1 + np.flatnonzero((ov >= 0.3 * sz) & (sz >= 0.05 * PPM ** 2)))
# the brow = its sculpted pad (CLAY decides the edge) + paint that lies on / right next to the pad
D = pad | (Bk & ndi.binary_dilation(pad, iterations=int(0.1 * PPM)))
info["pad_tail_mm2"] = round(float((pad & tailz).sum()) / PPM ** 2, 2)
pw = 30
D = ndi.binary_closing(np.pad(D, pw), structure=r.disk(CLOSE * PPM))[pw:-pw, pw:-pw]
D = ndi.binary_opening(D, structure=r.disk(OPEN * PPM))
D = ndi.gaussian_filter(D.astype(float), 0.12 * PPM) > 0.5
lab, k = ndi.label(D)
if k > 1:   # keep every piece of the sculpted brow >= 0.1 mm2 (the tail curl can be its own piece)
    sz = ndi.sum(D, lab, range(1, k + 1)); D = np.isin(lab, 1 + np.flatnonzero(sz >= 0.1 * PPM ** 2))
newb = np.where(tailz, D, Bimg | (Bk & ~tailz))
zone = tailz & ndi.binary_dilation(Bk | D, iterations=int(0.5 * PPM)) & np.isin(Limg, [r.SKIN, r.BLACK])
pal = np.array([[230, 186, 168], [20, 20, 22], [244, 244, 244], [212, 175, 55], [255, 204, 51], [0, 181, 27]], np.uint8)
dbg = np.full(fid.shape + (3,), 255, np.uint8); dbg[ok] = pal[np.clip(Limg[ok], 0, 5)]
e = newb ^ ndi.binary_erosion(newb, iterations=2); dbg[e & zone] = (255, 0, 0)
rg = np.stack([(np.clip((hp + 0.15) / 0.3, 0, 1) * 255).astype(np.uint8)] * 3, -1); rg[e & zone] = (255, 0, 0)
Image.fromarray(np.concatenate([dbg, rg], 1)).save(f"check/d2_design_side{SGN:+d}.png")
dd = lambda m: np.stack([m.astype(np.uint8) * 255] * 3, -1)
Image.fromarray(np.concatenate([dd(Bimg), dd(Bk), dd(pad), dd(tailz), dd(near)], 1)).save("check/d2_debug.png")
S = r.sdf(newb, PPM)
# visibility in the rotated frame
x, y = r.hmap.to_px(g, c); W = g["W"]; xi = np.clip(np.round(x).astype(int), 0, W - 1); yi = np.clip(np.round(y).astype(int), 0, W - 1)
inb = (x >= 0) & (y >= 0) & (x < W) & (y < W)
Hm = ndi.grey_dilation(np.where(ok, g["h"], -1e9), size=3)
nrmf = r.fnorm(V, F) @ nrm
vis = inb & (h2 >= Hm[yi, xi] - 0.3) & (nrmf > -0.2); vis[np.unique(fid[ok])] = True
inz = inb & zone[yi, xi] & vis & np.isin(L, [r.SKIN, r.BLACK]) & keep
# never touch the big hair body
inz &= ~hairf
vx = np.zeros(len(V), bool); vx[F[inz].ravel()] = True
z, fm, inz2, ncut = r.design_cut(z, S, g, inz, vx)
L2 = z["l"].astype(np.int64); A2f = r.job.areas(z["v"].astype(float), z["f"].astype(np.int64))
tob = inz2 & np.isfinite(fm) & (fm < 0) & (L2 == r.SKIN); tos = inz2 & np.isfinite(fm) & (fm > 0) & (L2 == r.BLACK)
L2[tob] = r.BLACK; L2[tos] = r.SKIN; z["l"] = L2.astype(np.uint8)
if "protect" in z:
    P = z["protect"].astype(bool); P[tob | tos] = True; z["protect"] = P
info.update({"SIDE": SGN, "PHI": PHI, "cut_faces": ncut, "faces": int(len(L2)), "skin_to_black_mm2": round(float(A2f[tob].sum()), 3),
             "black_to_skin_mm2": round(float(A2f[tos].sum()), 3)})
np.savez(dst, **z); json.dump(info, open(f"work/d2_side{SGN:+d}.json", "w"), indent=1); print(json.dumps(info))
