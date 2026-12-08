"""r1e E3b: glasses frame | skin colour line made a DESIGNED smooth line where the frame is fused to the face (nose pads,
cheeks, brow: the line runs over fused geometry, so its teeth are colour, not silhouette).  For each view (yaw 0, +-45
about his up axis, as g2) the frame as seen face-on is rasterised at PPM, opened + closed by R_OC mm (removes the
serrations of the sculpted rim foot) and its signed distance blurred by BLUR mm; every vertex in a band of BAND mm
round the current frame|skin line takes the field of the view it faces most squarely; conforming cut (face_trace
cut_split) along 0; the band faces take black (inside) / skin (outside).  Fill (src -1), cap, eyes/lash/brows
(protect) and anything not black/skin never change.  usage: e3b_frame2d.py in.npz prot.npy frame.npy out.npz"""
import sys, os, json, time
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1e, hmap  # noqa
sys.path.insert(0, str(r1e.r1d.ROOT / "scripts"))
from face_trace import cut_split  # noqa
sys.path.insert(0, str(r1e.r1d.ROOT / "projects/couple_gown_sherwani/color_r6")); import r6  # noqa
PPM = int(os.environ.get("PPM", 60)); R_OC = float(os.environ.get("R_OC", 0.15)); BLUR = float(os.environ.get("BLUR", 0.08))
BAND = float(os.environ.get("BAND", 0.45)); YAWS = [0.0, 45.0, -45.0]; OWN_MIN = float(os.environ.get("OWN_MIN", 0.35))
t0 = time.time(); info = {}
z = r1e.load(sys.argv[1], "groom"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
cap = z["cap"].astype(bool); src = z["src"].astype(np.int64)
prot = np.load(sys.argv[2]).astype(bool); frame = np.load(sys.argv[3]).astype(bool)
fill = (src == -1) & ~cap
o, eu, ev, en, _ = r1e.frame("groom")


def disk(r):
    r = max(1, int(round(r))); y, x = np.mgrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def basis(yaw):
    t = np.radians(yaw)
    en2 = np.cos(t) * en + np.sin(t) * eu; eu2 = np.cos(t) * eu - np.sin(t) * en
    return eu2 / np.linalg.norm(eu2), ev, en2 / np.linalg.norm(en2)


# band: faces near the frame|skin colour line (fused part only)
fa, fb = r6.adjacency(F)
isF = frame & (L == 1); isS = (L == 0) & ~frame
bd = (isF[fa] & isS[fb]) | (isF[fb] & isS[fa])
C = V[F].mean(1)
P = (C[fa[bd]] + C[fb[bd]]) / 2
dd, _ = cKDTree(P).query(C, distance_upper_bound=BAND)
band = np.isfinite(dd) & (isF | isS) & ~fill & ~cap & ~prot
info["band_faces"] = int(band.sum()); info["line_edges"] = int(bd.sum())
# per-view smoothed frame field
views = []
for y in YAWS:
    eu2, ev2, en2 = basis(y)
    g = hmap.grid(V, F, ~cap, o, eu2, ev2, en2, ab=(0.0, -0.5), half=11.0, ppm=PPM)
    fid = g["fid"]
    M = (fid >= 0) & (frame | fill)[np.clip(fid, 0, None)]
    M = ndi.binary_closing(ndi.binary_opening(M, structure=disk(R_OC * PPM)), structure=disk(R_OC * PPM))
    S = (ndi.distance_transform_edt(~M) - ndi.distance_transform_edt(M)) / PPM
    S = ndi.gaussian_filter(S, BLUR * PPM)
    views.append((g, S, en2))
# vertex owner view (smoothed vertex normals)
vn = np.zeros_like(V); fn_ = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
for k in range(3):
    np.add.at(vn, F[:, k], fn_)
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
vb = np.zeros(len(V), bool); vb[F[band].ravel()] = True
vfix = np.zeros(len(V), bool); vfix[F[~band].ravel()] = True     # vertices shared with outside faces stay off the cut
dots = np.stack([vn @ v[2] for v in views], 1); own = np.argmax(dots, 1)
sv = np.full(len(V), np.nan)
for k, (g, S, en2) in enumerate(views):
    m = np.flatnonzero(vb & (own == k) & (dots[:, k] > OWN_MIN))
    hv = (V[m] - o) @ en2
    hm = hmap.sample(np.where(np.isfinite(g["h"]), g["h"], -99), g, V[m], -99)
    m = m[hv > hm - 0.15]                      # visible in that view
    sv[m] = hmap.sample(S, g, V[m], np.nan)
# faces whose every vertex got a value are relabelled; vertices on the band border keep the old label's sign
oldsg = np.full(len(V), np.nan)
for lab_, sg_ in ((isF, -1.0), (isS, 1.0)):
    vv = np.zeros(len(V), bool); vv[F[lab_ & ~band].ravel()] = True
    oldsg[vv] = sg_ * 0.05
sv = np.where(vfix & np.isfinite(oldsg), oldsg, sv)
L0 = L.copy()
V, F, arrs, ncut = cut_split(V, F, sv, [L, cap, src, prot, frame, band, L0], tmin=0.06)
L, cap, src, prot, frame, band, L0 = arrs
s2 = np.full(len(V), np.nan); s2[:len(sv)] = sv; s2[len(sv):] = 0.0
fv = s2[F]; okf = band & np.isfinite(fv).all(1)
with np.errstate(invalid="ignore"):
    fm = fv.mean(1)
ONLY_TRIM = os.environ.get("ONLY_TRIM", "1") == "1"   # only trim black teeth (black -> skin); never grow black
cc_ = V[F].mean(1) - o
GA, GB = float(os.environ.get("GROW_AMAX", 3.3)), float(os.environ.get("GROW_BMIN", -1.5))
grow = okf & (fm < 0) & (not ONLY_TRIM) & (np.abs(cc_ @ eu) < GA) & (cc_ @ ev > GB)   # grow only at the nose pads
L[grow] = 1; L[okf & (fm > 0)] = 0
frame = (frame & ~(okf & (fm > 0))) | grow
A = r1e.areas(V, F)
info["cut_faces"] = int(ncut)
info["skin_to_black_mm2"] = round(float(A[(L0 == 0) & (L == 1)].sum()), 3)
info["black_to_skin_mm2"] = round(float(A[(L0 == 1) & (L == 0)].sum()), 3)
info["faces"] = len(F); info["seconds"] = round(time.time() - t0, 1)
z.update({"V": V, "f": F.astype(np.int32), "l": L.astype(np.int16), "cap": cap, "src": src})
r1e.save(sys.argv[4], z, "groom")
np.save(sys.argv[4].replace(".npz", "_prot.npy"), prot); np.save(sys.argv[4].replace(".npz", "_frame.npy"), frame)
json.dump(info, open(sys.argv[4] + ".json", "w"), indent=1); print(json.dumps(info))
