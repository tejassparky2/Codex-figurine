"""C5 (groom forehead hairline): min-cut on the sculpt crease (j2 / brow method) in the face-frame height map: markers =
hair core (black > BAND mm from the current hairline) and skin core (skin > BAND mm), watershed of the crease map
between them (the step foot of the hair mass), Gaussian SIG, conforming cut (hmap.Proj.vfield), specks.
usage: m8_hairline.py IN OUT"""
import sys, os, json
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import m_common as mc
import m_cut as mk
from m_common import hc, hmap
BAND = float(os.environ.get("BAND", 0.9)); RAISE = float(os.environ.get("RAISE", 0.12)); SIG = float(os.environ.get("SIG", 0.10)); PPM = 50
who = os.environ.get("WHO", "groom")
tin, tout = sys.argv[1], sys.argv[2]
z, m = mc.load_li(who) if tin == "li" else mc.load_m(who, tin)
V, F, L = z["V"], z["f"], z["l"]
o, eu, ev, en, _ = hc.frame(who)
C = V[F].mean(1); a, b, h = hc.abh(who, C)
Nf = mc.r6.normals(V, F)[0]
brow = (L == mc.BLACK) & (np.abs(a) < 9.0) & (b > 0.6) & (b < 5.0) & (h > -4.0)
info = {}
nrm = lambda x: x / np.linalg.norm(x)
VIEWS = {"fore": (1.0, 8.0, 7.5, en), "temple_L": (7.0, 1.5, 5.0, nrm(0.45 * en + 0.9 * eu)), "temple_R": (-7.0, 1.5, 5.0, nrm(0.45 * en - 0.9 * eu))}
for name in os.environ.get("VIEWS", "fore,temple_L,temple_R").split(","):
    a0, b0, half, nvec = VIEWS[name]
    C = V[F].mean(1); a, b, h = hc.abh(who, C)
    brow = (L == mc.BLACK) & (np.abs(a) < 9.0) & (b > 0.6) & (b < 5.0) & (h > -4.0)
    pr = hmap.Proj(V, F, o + a0 * eu + b0 * ev, nvec, ev, half, PPM, sel=~m["frame"])
    ok = pr.ok; fid = np.maximum(pr.ids, 0)
    Lim = np.where(ok, L[fid], -1)
    face_ok = ok & ((Nf[fid] @ nvec) > 0.35)
    hair = ok & (Lim == mc.BLACK) & ~brow[fid] & ~m["eye"][fid]
    skin = ok & ((Lim == mc.SKIN) | brow[fid])
    dh = ndi.distance_transform_edt(hair) / PPM; ds = ndi.distance_transform_edt(skin) / PPM
    Hn = np.where(ok, pr.H, np.nan); Hfill = np.where(ok, pr.H, np.nanmedian(pr.H[ok]))
    wgt = ndi.gaussian_filter(ok.astype(float), 1.0 * PPM); rel = Hfill - ndi.gaussian_filter(np.where(ok, Hfill, 0), 1.0 * PPM) / np.maximum(wgt, 1e-6)
    raised = ok & (rel > RAISE)
    mkr = np.zeros(Lim.shape, np.int32)
    mkr[hair & ((dh > BAND) | (raised & (dh > 0.15)))] = 1; mkr[skin & (ds > BAND) & ~raised] = 2; mkr[~face_ok] = 0
    if os.environ.get("BANDLIM") == "1":           # r1n: only pixels within BL mm of the current boundary may change
        BL = float(os.environ.get("BL", 0.4)); mkr[:] = 0
        mkr[hair & (dh > BL)] = 1; mkr[skin & (ds > BL)] = 2; mkr[~face_ok] = 0
    mkr[~ok] = 1 if False else mkr[~ok]
    Hf = mc.r6.__dict__.get("fill_nan", None)
    H = np.where(ok, pr.H, np.nanmin(pr.H[ok]) - 1.0)
    cr = hmap.crease(H, PPM, 0.04)
    cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 20).astype(np.float32), (0, 0), 1.5)
    ws = watershed(cr, mkr, mask=face_ok)           # the line runs along the crease ridge (max concavity)
    tgt = (ws == 1).astype(float)
    if os.environ.get("TOBLACK_ONLY") == "1":     # r1n: only skin -> black, and only on raised clay (no chips under lock tips)
        tgt = (hair | ((ws == 1) & (rel > float(os.environ.get("RMIN", 0.03))))).astype(float)
    tgt = np.where(face_ok, tgt, hair.astype(float))
    g = ndi.gaussian_filter(tgt, SIG * PPM)
    C = V[F].mean(1); a, b, h = hc.abh(who, C)
    brow = (L == mc.BLACK) & (np.abs(a) < 9.0) & (b > 0.6) & (b < 5.0) & (h > -4.0)
    allow = np.isin(L, [mc.SKIN, mc.BLACK]) & ~brow & ~m["eye"] & ~m["frame"] & ~m["protect"] & (b > (1.5 if name == "fore" else -4.0)) & ((Nf @ nvec) > 0.35)
    s = pr.vfield(V, F, g - 0.5, allow)
    # only within BAND of the current hairline (pixels between the markers)
    band_px = face_ok & (mkr == 0)
    near = np.zeros(len(F), bool); near[np.unique(pr.ids[band_px & (pr.ids >= 0)])] = True
    allow &= near
    s2 = np.full(len(V), np.nan); vv = np.unique(F[allow]); s2[vv] = s[vv]
    moved = float(((tgt > 0.5) != hair)[band_px].sum()) / PPM ** 2
    if os.environ.get("TOBLACK_ONLY") == "1":
        s2[np.unique(F[allow & (L == mc.BLACK)])] = np.abs(s2[np.unique(F[allow & (L == mc.BLACK)])]) + 1e-3   # black stays black
    z, m, inf = mk.field_cut(z, m, s2, allow, mc.BLACK, mc.SKIN, speck=0.05, name=f"hairline {name}")
    info[name] = dict(moved_px_mm2=round(moved, 3), **{k: v for k, v in inf.items() if k != "region"})
    V, F, L = z["V"], z["f"], z["l"]; Nf = mc.r6.normals(V, F)[0]
# C5 finish: specks, then the designed smooth line (csmooth sigma 0.4) on the skin|black hairline chains
C = V[F].mean(1); a, b, h = hc.abh(who, C)
brow = (L == mc.BLACK) & (np.abs(a) < 9.0) & (b > 0.6) & (b < 5.0) & (h > -4.0)
hz = (b > -4.0) & (b < 14) & (np.abs(a) < 12) & (a < float(os.environ.get("HZ_AMAX", 99))) & (h > -10) & np.isin(L, [mc.SKIN, mc.BLACK]) & ~brow & ~m["eye"] & ~m["frame"] & ~m["protect"]
L2 = mc.r6.clean_specks(V, F, L, hz, [mc.SKIN, mc.BLACK], 0.12, keep=z["cap"], log=lambda *x: None)
_, ar = mc.r6.normals(V, F); info["specks_mm2"] = round(float(ar[L2 != L].sum()), 3); z["l"] = L2
d = dict(v=V, f=F, l=L2, cap=z["cap"], src=(m["eye"] * 1 + m["frame"] * 2 + m["protect"] * 4).astype(np.int32), protect=m["protect"] | m["eye"] | m["frame"] | brow)
d2, inf = mc.csmooth.smooth_line(d, hz, mc.BLACK, mc.SKIN, sigma=float(os.environ.get("CS", 0.4)), band=0.45, min_len=2.0, speck=0.05, artefact=0.05, name="hairline", log=print)
sr = d2["src"]; m = dict(eye=(sr & 1) > 0, frame=(sr & 2) > 0, protect=(sr & 4) > 0)
z.update(V=d2["v"], f=d2["f"], l=d2["l"], cap=d2["cap"], v=np.zeros_like(d2["v"])); V, F = z["V"], z["f"]
info["csmooth"] = {k: v for k, v in inf.items() if k != "chains"}
op, nm = mk.topo_check(F)
info.update(open=op, nonman=nm, BAND=BAND, SIG=SIG)
print(json.dumps(info)); mc.save_m(who, tout, z, m)
json.dump(info, open(mc.CHK / f"m8_hairline_{who}_{tout}.json", "w"), indent=1)
