"""t23_hairline.py IN.npz OUT.npz DEBUG.jpg [A0 A1 B0 B1] : r8g, hairline = the OUTER edge of the sculpted strands (FACE_LESSONS H1/H2):
a watershed on the clay's concave crease between the hair core and the skin core, inside a band round the present hair edge (same method as
t20_brows / s_brows2 / r5_brows, applied to the hair).  Strand ends left skin become hair; hair flecks past the strands' foot become skin.
Env: YAW deg (turn the face frame about its up axis, + = toward her left; for the temples / the lock in front of her right ear),
BAND mm (default 1.0), DEPTH mm (front faces only, default 0.4), PPM (default 50).  Brows (black pieces not joined to the hair) are never touched.
Debug picture: clay | crease, red = old hair edge, green = new."""
import sys, os, json
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
sys.path.insert(0, "C:/Users/tejas/Documents/figurines/projects/couple_gown_sherwani/color_r8"); import hmap
os.environ.setdefault("IRIS_DA", "0.46")
import importlib.util
sp_ = importlib.util.spec_from_file_location("f3", os.path.join(HERE, "f3_eyes.py")); f3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(f3)
A0, A1_, B0, B1 = [float(x) for x in sys.argv[4:8]] if len(sys.argv) > 7 else (-14.0, 15.0, 3.5, 13.0)
PPM = int(os.environ.get("PPM", 50)); BAND = float(os.environ.get("BAND", 1.0)); DEPTH = float(os.environ.get("DEPTH", 0.4))
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); extra = {k: z[k] for k in z.files if k not in ("v", "f", "l")}
o, eu, ev, en = fgrid.frame(); th = np.radians(float(os.environ.get("YAW", 0)))
eu2 = np.cos(th) * eu - np.sin(th) * en; en2 = np.sin(th) * eu + np.cos(th) * en; eu, en = eu2, en2
C = V[F].mean(1); q = C - o
keep = (q @ eu > A0 - 3) & (q @ eu < A1_ + 3) & (q @ ev > B0 - 3) & (q @ ev < B1 + 3) & (np.linalg.norm(q, axis=1) < 22)
g = fgrid.grid(V, F, keep, o, eu, ev, en, A0, A1_, B0, B1, PPM); fid = g["fid"]; ok = fid >= 0; H = np.where(ok, g["h"], np.nan)
lab = np.where(ok, L[np.clip(fid, 0, None)], -1)
blk = lab == 1; cl, n = ndi.label(blk); sizes = ndi.sum(blk, cl, range(1, n + 1))
hair = np.zeros(H.shape, bool)
for i in range(n):
    m = cl == i + 1; border = m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any()
    if border and sizes[i] > 4 * PPM * PPM: hair |= m
other = (lab >= 2)
brow = blk & ~hair
band = ndi.binary_dilation(hair, iterations=int(BAND * PPM)) & ~ndi.binary_erosion(hair, iterations=int(0.3 * PPM))
M = band & np.isfinite(H) & ~ndi.binary_dilation(brow | other, iterations=int(0.4 * PPM))
cr = hmap.crease(H, PPM, float(os.environ.get("CSCALE", 0.04))); cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 10).astype(np.float32), (0, 0), 1.0)
mk = np.zeros(H.shape, np.int32); mk[~M & ~hair] = 1; mk[~M & hair] = 2; mk[~np.isfinite(H)] = 1
ws = watershed(cr, mk); NEW = (ws == 2)
NEW = ndi.gaussian_filter(NEW.astype(np.float32), float(os.environ.get("SMOOTH", 0.07)) * PPM) > 0.5
NEW = np.where(M, NEW, hair)
rep = dict(band_mm2=round(float(M.sum()) / PPM / PPM, 2), gained_mm2=round(float((NEW & ~hair).sum()) / PPM / PPM, 3), lost_mm2=round(float((hair & ~NEW).sum()) / PPM / PPM, 3))
print(rep)
vis = hmap.vis(H); vis = cv2.cvtColor(vis, cv2.COLOR_GRAY2BGR) if vis.ndim == 2 else vis
cv_ = hmap.vis(cr, 0, 4); cv_ = cv2.cvtColor(cv_, cv2.COLOR_GRAY2BGR) if cv_.ndim == 2 else cv_
for im in (vis, cv_):
    for msk, col in ((hair, (0, 0, 255)), (NEW, (0, 255, 0))):
        cs, _ = cv2.findContours(msk.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(im, cs, -1, col, 1)
cv2.imwrite(sys.argv[3], np.vstack([vis, cv_]))
SD = hmap.sdf_of(NEW, PPM, 0.05 * PPM)
hfill = np.where(np.isfinite(g["h"]), g["h"], -99.0)
qv = V - o; hV = qv @ en; hm = fgrid.sample(hfill, g, V, -99); inM = fgrid.sample(M.astype(np.float32), g, V, 0.0) > 0.5
vm = np.flatnonzero(inM & (hV > hm - DEPTH - 0.3)); sv = np.full(len(V), np.nan); sv[vm] = fgrid.sample(SD.astype(np.float64), g, V[vm], 9.0)
fk = [k for k in extra if len(extra[k]) == len(F)]; arrs = [L] + [extra[k] for k in fk]
V, F, arrs, ncut = f3.cut_split(V, F, sv, arrs, tmin=0.06); L = arrs[0]
C = V[F].mean(1); qc = C - o; hc = qc @ en; hmc = fgrid.sample(hfill, g, C, -99); A1 = f3.areas(V, F)
sdc = fgrid.sample(SD.astype(np.float64), g, C, 9.0); inMc = fgrid.sample(M.astype(np.float32), g, C, 0.0) > 0.5
front = hc > hmc - DEPTH
to_b = inMc & front & (sdc < 0) & (L == 0); to_s = inMc & front & (sdc > 0) & (L == 1)
L[to_b] = 1; L[to_s] = 0; rep.update(cuts=int(ncut), skin_to_hair_mm2=round(float(A1[to_b].sum()), 3), hair_to_skin_mm2=round(float(A1[to_s].sum()), 3))
print(json.dumps(rep))
out = {"v": V, "f": F.astype(np.int32), "l": L.astype(np.int16)}
for k, arr in zip(fk, arrs[1:]): out[k] = arr
for k in extra:
    if k not in out: out[k] = extra[k]
np.savez(sys.argv[2], **out)
