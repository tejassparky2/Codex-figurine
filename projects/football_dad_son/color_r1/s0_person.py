"""color_r1 s0: person map (0 dad, 1 boy) on the one-piece mesh = binary min-cut, seeds on unambiguous regions,
pairwise cost cheap on concave creases (contacts: dad's hand on the boy's shoulder, the boy against the dad's side).
Only for per-person cleanup / face_trace; the model stays ONE piece.  out: work/person.npy (int8, base face order)"""
import sys, time
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, maxflow, job, meshops
t0 = time.time()
V, F, _ = job.base(); n = len(F); c = V[F].mean(1); x, y, z = c.T
nrm, area = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V))
EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
w = EL * np.where(convex, 1.0, np.exp(-(ang / 20.0) ** 2) + 0.02)
HD = job.heads(); dad_o = HD["person1"]["origin"]; boy_o = np.array([27.07, -31.13, 130.59])
ball_c = np.array([50.0, -14.0, 82.0])
dad = (x < -14) | (np.linalg.norm(c - dad_o, axis=1) < 14) | ((z < 22) & (y > 12))
boy = (np.linalg.norm(c - boy_o, axis=1) < 12) | (np.linalg.norm(c - ball_c, axis=1) < 9) | ((z < 22) & (x > 15) & (y < -5))
both = dad & boy; dad &= ~both; boy &= ~both
BIG = 1e6
g = maxflow.Graph[float](n, len(fa)); g.add_nodes(n)
g.add_edges(fa, fb, w, w)
g.add_grid_tedges(np.arange(n), np.where(dad, BIG, 0.0), np.where(boy, BIG, 0.0)); g.maxflow()
P = g.get_grid_segments(np.arange(n)).astype(np.int8)        # True = sink side = boy
np.save(job.H / "work/person.npy", P)
cut = P[fa] != P[fb]
print(f"dad {area[P == 0].sum():.0f} mm2, boy {area[P == 1].sum():.0f} mm2, seam {EL[cut].sum():.1f} mm, "
      f"{time.time() - t0:.0f} s")
