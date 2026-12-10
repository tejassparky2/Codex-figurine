"""A17w: where are the moon's thin (<0.8 mm ray) faces? 2D histogram in the moon frame (u, v rel. to O) + orb distance."""
import json, numpy as np, trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector
F_ = json.load(open('a17w_frame.json')); O, UP, EL, NC = (np.array(F_[k]) for k in ('O', 'up_c', 'e_lat', 'n_c'))
z = np.load('staff_a17w.npz'); V = z['v'].astype(float); F = z['f'].astype(np.int64); K = z['kind']
me = trimesh.Trimesh(V, F, process=False); c = V[F].mean(1); n = me.face_normals; ri = RayMeshIntersector(me)
OC = np.array(json.load(open('a17w_orb.json'))['OC'])
idx = np.where((K == 16) & (me.area_faces > 1e-5))[0]; o = c[idx] - n[idx] * 1e-4
loc, ir, it = ri.intersects_location(o, -n[idx], multiple_hits=False); th = np.full(len(idx), 99.); th[ir] = np.linalg.norm(loc - o[ir], axis=1)
hitk = np.full(len(idx), -1); hitk[ir] = K[it]
b = th < 0.8; q = c[idx[b]] - O; u, v, w = q @ EL, q @ UP, q @ NC; do = np.linalg.norm(c[idx[b]] - OC, axis=1)
print("thin", b.sum(), "hit kinds", np.unique(hitk[b], return_counts=True))
print("orb dist <", F_['R_ORB'] + 1.0, ":", (do < F_['R_ORB'] + 1.0).sum())
H, ue, ve = np.histogram2d(u, v, bins=[np.arange(-14, 15, 2), np.arange(-14, 18, 2)])
for j in range(H.shape[1] - 1, -1, -1): print("v %5.0f " % ve[j], " ".join("%4d" % x for x in H[:, j]))
print("u      ", " ".join("%4.0f" % x for x in ue[:-1]))
print("tips", F_['tips'], "w range", w.min().round(2), w.max().round(2))
