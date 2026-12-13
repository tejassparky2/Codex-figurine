"""krishna color_r1 s3 (copy of seated_sweatshirt_mala/color_r1/s3_split.py; input labels_s2b): zone reset + contour split (smooth sub-triangle cuts on every label boundary, watertight).
  - eye zones (texture eye blobs, s1 black/white within 1.6 mm of the sculpt-traced openings, face frame) -> skin:
    the eyes are DESIGNED in s4 (PROVEN C3), so the split must not cut the texture eye there
  - black specks (< 2 mm2, not the hair) anywhere on the face -> skin (brows / moustache are designed in s4)
  - Codex contour_split.py --t-iter 10 (RULES 9.4: 10 allowed, as the delivered family v10; iter 0 keeps crescents)
in : work/base.npz, work/labels_s2b.npy      out: work/cs.npz (v, f, l, parent -> base face), work/s3.json"""
import sys, json, subprocess, time
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, job
import meshops, hmap
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, str(job.H / "tools"))
import eyefit

t0 = time.time(); rep = {}
z = job.load("base.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); n = len(F)
L = np.load(job.W / "labels_s2b.npy").astype(np.int64)
_, area = meshops.face_normals_areas(V, F); c = V[F].mean(1)
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]
ef = eyefit.fit(V, F, z["rgb"])
reset = np.zeros(n, bool)
for e in ("eye_l", "eye_r"):
    r = ef[e]; g = r["g"]
    zone = ndi.binary_dilation(r["mask"], iterations=int(1.6 * eyefit.PPM))
    inz = hmap.sample(zone.astype(float), g, c, 0.0) > 0.5
    reset |= inz & np.isin(L, [job.BLACK, job.WHITE]) & ((c - o) @ en > -6)
rep["eye_zone_reset_mm2"] = round(float(area[reset].sum()), 2)
L[reset] = job.SKIN
# black specks on the face not connected to the hair
fa, fb, _ = meshops.face_adjacency(F, len(V))
bk = L == job.BLACK; same = bk[fa] & bk[fb]
nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
ca = np.bincount(comp, weights=area * bk, minlength=nc)
sp = bk & (ca[comp] < 2.0)
rep["black_specks_to_skin_mm2"] = round(float(area[sp].sum()), 3)
L[sp] = job.SKIN
np.save(job.W / "labels_s3.npy", L.astype(np.uint8))
np.savez(job.W / "s3_mesh.npz", v=V, f=F.astype(np.int32))
CS = str(job.ROOT.parent / "Codex-figurine/wedding-u1-skill/coloring/contour_split.py")
subprocess.run([sys.executable, CS, str(job.W / "s3_mesh.npz"), str(job.W / "labels_s3.npy"), str(job.W / "cs_raw.npz"),
                "--t-iter", "10"], check=True)
cz = np.load(job.W / "cs_raw.npz")
np.savez(job.W / "cs.npz", v=cz["v"], f=cz["f"], l=cz["l"].astype(np.uint8), parent=cz["parent"])
rep["faces_in_out"] = [n, int(len(cz["f"]))]
rep["open_edges"] = int(meshops.open_edge_count(cz["f"].astype(np.int64), len(cz["v"])))
rep["seconds"] = round(time.time() - t0, 1)
json.dump(rep, open(job.W / "s3.json", "w"), indent=1)
print(json.dumps(rep, indent=1))
