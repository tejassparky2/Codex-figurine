"""krishna color_r1 s7c (on work/krishna_r1.npz, in place; copy krishna_r1_pre7c.npz):
 1. feather eye centre (variant A black): s2b's x-z hole fill caught only part of the centre (renders r1 first pass:
    the sculpted heart stayed green).  Now: every green/black piece on the feather front ENCLOSED by gold (component
    of {green, black} faces in the feather box, < 40 mm2, centroid within 4 mm of the s2b centre) -> black; saved as
    work/feather_centre_final.npy (per final face) for the B (blue) render.
 2. tilak: gold pieces < 3 mm2 in the forehead box above the new arm tops (left from the s4 arms under the hair) -> skin."""
import sys, json, shutil
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, job, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
src = job.W / "krishna_r1.npz"
if not (job.W / "krishna_r1_pre7c.npz").exists():
    shutil.copy(src, job.W / "krishna_r1_pre7c.npz")
z = dict(np.load(job.W / "krishna_r1_pre7c.npz"))
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); P = z["protect"].astype(bool)
n = len(F); c = V[F].mean(1); A = meshops.face_areas(V, F); fa, fb, _ = meshops.face_adjacency(F, len(V))
rep = {}


def comps(m):
    s = m[fa] & m[fb]
    return connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(n, n)), directed=False)


s2b = json.load(open(job.W / "s2b.json")); fc = np.array(s2b["feather_centre_xyz"])
box = (c[:, 2] > 106) & (c[:, 0] > -4) & (c[:, 0] < 17) & (c[:, 1] < 3)
m = box & np.isin(L, [job.GREEN, job.BLACK])
nc, cp = comps(m); ca = np.bincount(cp, weights=A * m, minlength=nc)
cen_xyz = np.zeros((nc, 3)); np.add.at(cen_xyz, cp[m], c[m] * A[m, None]); cen_xyz /= np.maximum(ca, 1e-9)[:, None]
pick = m & (ca[cp] < 40) & (np.linalg.norm(cen_xyz[cp] - fc, axis=1) < 4.0)
rep["feather_centre_mm2"] = round(float(A[pick].sum()), 2)
L[pick] = job.BLACK; P[pick] = True
np.save(job.W / "feather_centre_final.npy", pick)
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]
s7b = json.load(open(job.W / "s7b.json"))
q = c - o; a, b, w = q @ eu, q @ ev, q @ en
mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]; sc = job.s0()["scale"]
em = 0.5 * (np.array(mi["eye_l"]["iris_uv"]) + np.array(mi["eye_r"]["iris_uv"])) * sc
g = L == job.GOLD
nc, cp = comps(g); ca = np.bincount(cp, weights=A * g, minlength=nc)
stray = g & (ca[cp] < 3.0) & (np.abs(a - em[0]) < 5) & (b > s7b["arm_top_b"] - 0.2) & (b < s7b["arm_top_b"] + 8) & (w > -6)
rep["tilak_stray_gold_to_skin_mm2"] = round(float(A[stray].sum()), 3)
L[stray] = job.SKIN; P[stray] = False
z["l"] = L.astype(np.uint8); z["protect"] = P
np.savez(src, **z); json.dump(rep, open(job.W / "s7c.json", "w"), indent=1); print(rep)
