"""r3g: the groom's skin pocket where the moustache meets the beard (viewer-left mouth corner) + the brown speck in the
beard.  Front raster (hero direction, view +y) round P: clay roughness = local std of DoG(0.03, 0.15 mm) of the height
map (beard strands rough, cheek / lip smooth).  Pocket = skin pixels whose roughness > RT, connected to the skin pocket
seed, below the row ZMAX (mm above P, keeps the cheek above) -> black; faces by pixel majority.  Speck = the brown
(label 3) face component containing SPECK (x,y,z) -> black.
usage: g3_pocket.py IN.npz OUT.npz PX,PY,PZ SPECKX,SPECKY,SPECKZ [--probe]"""
import sys, os, json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts"))
from face_trace import _ortho_raster  # noqa: E402
E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
PPM, RT, ZMAX, HALF = 100, E("RT", 0.012), E("ZMAX", 0.3), E("HALF", 1.6)
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); L0 = L.copy()
C = V[F].mean(1); A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
P = np.array([float(t) for t in sys.argv[3].split(",")]); S = np.array([float(t) for t in sys.argv[4].split(",")])
R = np.array([1.0, 0, 0]); U = np.array([0, 0, 1.0]); N = np.array([0, -1.0, 0])
sel = np.flatnonzero(np.linalg.norm(C - P, axis=1) < 3.5)
hm, ids = _ortho_raster(V, F[sel], P, R, U, N, HALF, HALF, PPM); ok = ids >= 0; Hh, Ww = ids.shape
fid = np.where(ok, sel[np.maximum(ids, 0)], -1); lab = np.where(ok, L[np.maximum(fid, 0)], -1)
_, ind0 = ndi.distance_transform_edt(~ok, return_indices=True); hmf = np.where(ok, hm, hm[ind0[0], ind0[1]])
dog = ndi.gaussian_filter(hmf, 0.03 * PPM) - ndi.gaussian_filter(hmf, 0.15 * PPM)
rough = np.sqrt(ndi.uniform_filter(dog ** 2, int(0.2 * PPM)))
info = {"rough_skin_median": round(float(np.median(rough[lab == 0])), 4), "rough_black_median": round(float(np.median(rough[lab == 1])), 4)}
rows = np.arange(Hh)[:, None]; below = rows > (HALF - ZMAX) * PPM
if E("SMOOTHT", 1) > 0:
    # the clay's smooth (skin) region, its edge SDF-smoothed (SIG mm): skin outside it, below ZMAX, -> black; the edit
    # fades out toward the raster border (no step where the window ends)
    sm_ = ndi.binary_opening(ok & (rough <= RT), iterations=3); lb_, n_ = ndi.label(sm_)
    if n_ > 1:
        sm_ = lb_ == 1 + int(np.argmax(ndi.sum(np.ones_like(lb_), lb_, range(1, n_ + 1))))
    sd_ = ndi.distance_transform_edt(~sm_) - ndi.distance_transform_edt(sm_)
    sm_ = ndi.gaussian_filter(sd_.astype(np.float64), E("SIG", 0.12) * PPM) <= 0
    edge_ok = np.zeros((Hh, Ww), bool); m_ = int(E("BORDER", 0.35) * PPM); edge_ok[m_:Hh - m_, m_:Ww - m_] = True
    pocket = ok & (lab == 0) & ~sm_ & below & edge_ok
    pocket = ndi.binary_opening(pocket, iterations=4)
else:
    pocket = ok & (lab == 0) & (rough > RT) & below
    pocket = ndi.binary_opening(pocket, iterations=3)
inv = np.searchsorted(np.unique(fid[ok]), fid[ok]); uf = np.unique(fid[ok])
cnt = np.zeros(len(uf)); hit = np.zeros(len(uf)); np.add.at(cnt, inv, 1); np.add.at(hit, inv, pocket[ok])
pf = uf[(hit / cnt > 0.5) & (L[uf] == 0)]
L[pf] = 1
# speck: brown component (shared edges) containing the face nearest S
s0 = int(np.argmin(np.linalg.norm(C - S, axis=1) + 1e3 * (L != 3)))
bf = np.flatnonzero((L == 3) & (np.linalg.norm(C - S, axis=1) < 3.0)); Fb = F[bf]
ee = np.concatenate([Fb[:, [0, 1]], Fb[:, [1, 2]], Fb[:, [2, 0]]]); ee.sort(1); fi = np.tile(np.arange(len(bf)), 3)
key = ee[:, 0] * (len(V) + 1) + ee[:, 1]; o = np.argsort(key); ks = key[o]; sm = ks[1:] == ks[:-1]
g = coo_matrix((np.ones(sm.sum()), (fi[o][:-1][sm], fi[o][1:][sm])), shape=(len(bf), len(bf)))
_, lb = connected_components(g, directed=False); sp = bf[lb == lb[np.flatnonzero(bf == s0)[0]]]
info.update(pocket_skin_to_black_mm2=round(float(A[pf].sum()), 3), pocket_faces=int(len(pf)),
            speck_brown_to_black_mm2=round(float(A[sp].sum()), 3), speck_faces=int(len(sp)))
if "--probe" not in sys.argv:
    L[sp] = 1
    z["l"] = L.astype(z["l"].dtype); np.savez(sys.argv[2], **z)
vis = np.full((Hh, Ww, 3), 200, np.uint8); vis[lab == 0] = (230, 186, 168); vis[lab == 1] = (25, 25, 25); vis[lab == 3] = (141, 73, 49)
rv_ = np.clip(rough / (3 * RT) * 255, 0, 255).astype(np.uint8); rimg = np.stack([rv_] * 3, -1)
v2 = vis.copy(); v2[pocket] = (255, 0, 0); v2[int((HALF - ZMAX) * PPM), :] = (0, 200, 255)
Image.fromarray(np.concatenate([vis, rimg, v2], 1)).save(sys.argv[2].replace(".npz", "_pocket.png"))
print(info); json.dump(info, open(sys.argv[2] + ".json", "w"))
