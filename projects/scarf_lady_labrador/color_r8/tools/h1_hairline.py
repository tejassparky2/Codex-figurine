"""h1_hairline.py IN.npz OUT.npz DEBUG.jpg A0 A1 B0 B1 : r8h hairline = ONE smooth curve on the OUTER edge of the sculpted strands
(FACE_LESSONS H1/H2), in her face frame turned by env YAW / ELEV.  Port of t23_hairline (r8g) with a different hair mask:
  strands = the crease watershed (t23) OR the clay raised above the forehead (relief = height - forehead extrapolated from the skin core by
  normalised convolution, > RELIEF mm), inside a band of BAND mm round the present hair edge;
  outer envelope = closing CLOSE mm (fills the notches between strand tips), skin pockets enclosed by hair -> hair, black flecks not joined
  to the hair core -> skin; then the outline is smoothed as ONE curve (gaussian SMOOTH mm on the mask, threshold 0.5).
The new outline is cut into the triangles (face_trace.cut_split, conforming) and every face in the band is labelled by its side:
hair side black, forehead side skin.  Brows, eyes and every label >= 2 (dilated 0.4 mm) are excluded from the band.
Env: PPM (60), BAND (1.2), RELIEF (0.06), CLOSE (0.30), SMOOTH (0.25), DEPTH (0.45: front faces only), KEEPOUT=u0,u1,v0,v1;... (boxes never
changed), SAVECURVE=path.npy (the new outline in u,v mm, for pictures), TUBE mm (keep the smooth curve within TUBE of the traced edge), CAMW=YAW,EL (world camera, h0_probe)."""
import sys, os, json
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
sys.path.insert(0, "C:/Users/tejas/Documents/figurines/projects/couple_gown_sherwani/color_r8"); import hmap
sys.path.insert(0, str(fgrid.ROOT / "scripts")); from face_trace import cut_split  # noqa
from h0_probe import frame_turned

A0, A1_, B0, B1 = [float(x) for x in sys.argv[4:8]]
E = lambda k, d: float(os.environ.get(k, d))
PPM = int(E("PPM", 60)); BAND = E("BAND", 1.2); DEPTH = E("DEPTH", 0.45); RT = E("RELIEF", 0.06); CLOSE = E("CLOSE", 0.30); SM = E("SMOOTH", 0.25)
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); extra = {k: z[k] for k in z.files if k not in ("v", "f", "l")}
o, eu, ev, en = frame_turned(E("YAW", 0), E("ELEV", 0))
C = V[F].mean(1); q = C - o
keep = (q @ eu > A0 - 3) & (q @ eu < A1_ + 3) & (q @ ev > B0 - 3) & (q @ ev < B1 + 3) & (np.linalg.norm(q, axis=1) < 30)
g = fgrid.grid(V, F, keep, o, eu, ev, en, A0, A1_, B0, B1, PPM); fid = g["fid"]; ok = fid >= 0; H = np.where(ok, g["h"], np.nan)
lab = np.where(ok, L[np.clip(fid, 0, None)], -1)
r = lambda mm: max(1, int(round(mm * PPM)))
disk = lambda mm: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r(mm) + 1, 2 * r(mm) + 1)).astype(bool)
blk = lab == 1; cl, n = ndi.label(blk); sizes = ndi.sum(blk, cl, range(1, n + 1))
hair = np.zeros(H.shape, bool)
for i in range(n):
    m = cl == i + 1; border = m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any()
    if border and sizes[i] > E("HAIRMIN", 25) * PPM * PPM: hair |= m   # r8h: 25 mm2 (a brow touching the window border is NOT hair; 4 mm2 took her right brow)
brow = blk & ~hair; other = lab >= 2
nogo = ndi.binary_dilation(brow | other, structure=disk(0.4))
ko = np.zeros(H.shape, bool)
for bx in [b for b in os.environ.get("KEEPOUT", "").split(";") if b]:
    u0, u1, v0, v1 = [float(t) for t in bx.split(",")]
    ko[(g["a"] > u0) & (g["a"] < u1) & (g["b"] > v0) & (g["b"] < v1)] = True
band = ndi.binary_dilation(hair, structure=disk(BAND)) & ~ndi.binary_erosion(hair, structure=disk(min(BAND, 0.8)))
M = band & np.isfinite(H) & ~nogo & ~ko
# 1 crease watershed (t23)
cr = hmap.crease(H, PPM, E("CSCALE", 0.04)); cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 10).astype(np.float32), (0, 0), 1.0)
mk = np.zeros(H.shape, np.int32); mk[~M & ~hair] = 1; mk[~M & hair] = 2; mk[~np.isfinite(H)] = 1
WS = watershed(cr, mk) == 2
# 2 relief over the forehead (normalised convolution from the skin core)
core = (lab == 0) & ~ndi.binary_dilation(hair, structure=disk(BAND + 0.2)) & np.isfinite(H)
sg = 1.0 * PPM; Hn = np.nan_to_num(H)
num = cv2.GaussianBlur((Hn * core).astype(np.float64), (0, 0), sg); den = cv2.GaussianBlur(core.astype(np.float64), (0, 0), sg)
HF = np.where(den > 1e-3, num / np.maximum(den, 1e-9), np.nan); REL = H - HF
RAISED = np.nan_to_num(REL, nan=0) > RT
NEW = hair | (M & (WS | RAISED))
# 3 outer envelope: close, pockets -> hair, flecks -> skin
NEW = cv2.morphologyEx(NEW.astype(np.uint8), cv2.MORPH_CLOSE, disk(CLOSE).astype(np.uint8)).astype(bool)
sk = ~NEW; cs, nc = ndi.label(sk); big = np.zeros(nc + 1, bool)
if nc:
    sz = ndi.sum(sk, cs, range(1, nc + 1)); big[1:] = sz > 0.6 * PPM * PPM
    # a pocket touching the window border is the forehead / background, never filled
    for e_ in (cs[0], cs[-1], cs[:, 0], cs[:, -1]): big[np.unique(e_)] = True
big[0] = True; NEW |= ~big[cs]
hb, nh = ndi.label(NEW); keepc = np.zeros(nh + 1, bool); keepc[np.unique(hb[hair & NEW])] = True; keepc[0] = False; NEW = keepc[hb]
# 4 one smooth curve
NC = NEW.copy(); NEW = ndi.gaussian_filter(NEW.astype(np.float32), SM * PPM) > 0.5
TUBE = E("TUBE", 0)   # > 0: the smooth curve is kept inside a tube of TUBE mm round the traced (closed) strand edge = on the clay (bare_edge min-w 0.1)
if TUBE > 0:
    sdc = hmap.sdf_of(hair if os.environ.get("TUBEREF") else NC, PPM, 0.6); sds = hmap.sdf_of(NEW, PPM, 0.6)   # TUBEREF=1 (r8i): tube round the PRESENT paint edge (moves <= TUBE mm)
    NEW = ndi.gaussian_filter(np.clip(sds, sdc - TUBE, sdc + TUBE), 0.05 * PPM) < 0
NEW = np.where(M, NEW, hair)
rep = dict(win=[A0, A1_, B0, B1], yaw=E("YAW", 0), band_mm2=round(float(M.sum()) / PPM ** 2, 2), gained_mm2=round(float((NEW & ~hair).sum()) / PPM ** 2, 3),
           lost_mm2=round(float((hair & ~NEW).sum()) / PPM ** 2, 3))
print(rep)
# debug: clay | crease with old (red) / new (green) outline, and the relief (blue = raised)
clay = np.ascontiguousarray(fgrid.shade(V, F, g)[..., ::-1]); cv_ = hmap.vis(cr, 0, 4)
rl = clay.copy(); rl[RAISED & M] = (0.5 * rl[RAISED & M] + [120, 60, 0]).astype(np.uint8)
for im in (clay, cv_, rl):
    for msk, col in ((hair, (0, 0, 255)), (NEW, (0, 200, 0))):
        cs_, _ = cv2.findContours(msk.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); cv2.drawContours(im, cs_, -1, col, 1)
cv2.imwrite(sys.argv[3], np.vstack([clay, rl]))
if os.environ.get("SAVECURVE"):
    cs_, _ = cv2.findContours(NEW.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    np.save(os.environ["SAVECURVE"], np.array([np.c_[c[:, 0, 0] / PPM + A0, B1 - c[:, 0, 1] / PPM] for c in cs_], dtype=object), allow_pickle=True)
if os.environ.get("DRY"): sys.exit(0)
# 5 conforming cut along the new outline, then label by side
SD = hmap.sdf_of(NEW, PPM, 0.05 * PPM)
hfill = np.where(np.isfinite(g["h"]), g["h"], -99.0)
hV = (V - o) @ en; hm = fgrid.sample(hfill, g, V, -99); inM = fgrid.sample(M.astype(np.float32), g, V, 0.0) > 0.5
vm = np.flatnonzero(inM & (hV > hm - DEPTH - 0.3)); sv = np.full(len(V), np.nan); sv[vm] = fgrid.sample(SD.astype(np.float64), g, V[vm], 9.0)
fk = [k for k in extra if len(extra[k]) == len(F)]; arrs = [L] + [extra[k] for k in fk]
V, F, arrs, ncut = cut_split(V, F, sv, arrs, tmin=0.06); L = arrs[0]
C = V[F].mean(1); hc = (C - o) @ en; hmc = fgrid.sample(hfill, g, C, -99)
A1 = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
sdc = fgrid.sample(SD.astype(np.float64), g, C, 9.0); inMc = fgrid.sample(M.astype(np.float32), g, C, 0.0) > 0.99
front = hc > hmc - DEPTH
to_b = inMc & front & (sdc < 0) & (L == 0); to_s = inMc & front & (sdc > 0) & (L == 1)
L[to_b] = 1; L[to_s] = 0; rep.update(cuts=int(ncut), skin_to_hair_mm2=round(float(A1[to_b].sum()), 3), hair_to_skin_mm2=round(float(A1[to_s].sum()), 3))
print(json.dumps(rep))
out = {"v": V, "f": F.astype(np.int32), "l": L.astype(np.int16)}
for k, arr in zip(fk, arrs[1:]): out[k] = arr
for k in extra:
    if k not in out: out[k] = extra[k]
np.savez(sys.argv[2], **out); json.dump(rep, open(sys.argv[2] + ".json", "w"))
