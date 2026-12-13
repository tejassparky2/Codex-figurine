"""color_r1 stage 4: his glasses = the whole sculpted frame black (RULES 4.5), found by GEOMETRY, not texture.
A face in the box round his eyes belongs to the frame when the solid behind it is thin: a ray from just inside the
face along its inward normal leaves the solid within THIN mm (rims, bridge, temple arms are ~1-1.5 mm; the head is
> 10 mm).  Skin / white faces there -> black; black faces that are NOT thin and sit on the eyes' own surface are
left to the eye design (face_trace).  Renders decide; numbers printed.
usage: s4_glasses.py in.npz out.npz"""
import sys, json
sys.path.insert(0, "projects/couple_green_saree/color_v8")
import numpy as np, v8 as job
import trimesh

THIN = 2.2
z = dict(np.load(sys.argv[1]))
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); per = z["person"]
fr = json.load(open("projects/couple_green_saree/color_v8/work/frames.json"))["groom"]
o, R, U, N = (np.asarray(fr[k], float) for k in ("origin", "right", "up", "normal")); D = fr["interocular_mm"]
c = V[F].mean(1); rel = c - o
u, v, n = rel @ R / D, rel @ U / D, rel @ N
box = (per == 0) & (np.abs(u) < 1.35) & (v > -0.75) & (v < 0.6) & (n > -1.2 * D)
idx = np.flatnonzero(box)
m = trimesh.Trimesh(V, F, process=False)
fn = m.face_normals[idx]
org = c[idx] - fn * 1e-3
loc, ri, ti = m.ray.intersects_location(org, -fn, multiple_hits=False)
t = np.full(len(idx), np.inf)
t[ri] = np.linalg.norm(loc - org[ri], axis=1)
thin = t < THIN
area = m.area_faces[idx]
# keep only big connected pieces of thin faces (the frame); thin nostril wings / ear rims are small pieces
sys.path.insert(0, "scripts")
import meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
fa, fb, _ = meshops.face_adjacency(F, len(V))
pos = -np.ones(len(F), np.int64); pos[idx[thin]] = np.arange(thin.sum())
k = (pos[fa] >= 0) & (pos[fb] >= 0)
nt = int(thin.sum())
g = coo_matrix((np.ones(k.sum()), (pos[fa[k]], pos[fb[k]])), shape=(nt, nt))
ncomp, cl = connected_components(g, directed=False)
ca = np.bincount(cl, weights=area[thin], minlength=ncomp)
keep = ca[cl] >= 8.0
print(f"thin pieces {ncomp}; kept {int((ca >= 8.0).sum())} (areas {np.round(np.sort(ca)[::-1][:6], 1).tolist()})")
tt = np.flatnonzero(thin); thin[tt[~keep]] = False
chg = thin & np.isin(L[idx], [job.SKIN, job.WHITE])
print(f"box {len(idx)} faces; thin {thin.sum()} ({area[thin].sum():.1f} mm2); skin/white -> black {chg.sum()} "
      f"({area[chg].sum():.2f} mm2); thin faces already black {(thin & (L[idx] == job.BLACK)).sum()}")
L[idx[chg]] = job.BLACK
z["l"] = L.astype(np.uint8)
pr = z["protect"].astype(bool); pr[idx[thin]] = True; z["protect"] = pr
np.save(sys.argv[2].replace(".npz", "_glasses.npy"), np.isin(np.arange(len(F)), idx[thin]))
np.savez(sys.argv[2], **z)
