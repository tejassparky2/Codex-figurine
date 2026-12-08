"""color_r1 s5b: the ball as a DESIGNED truncated icosahedron (review 2026-12-08 item 6: sawtoothed pentagon edges;
the seam-cell trace found 1 cell and the 3D smoothing left the sawtooth).  Sphere fit to the ball faces; pentagon
centres = icosahedron vertices, oriented by Kabsch on the observed blue patch centroids (each matched to its nearest
vertex, iterated); a direction d is inside pentagon i when d.p_i > W * d.h for each of its 5 neighbouring hexagon
centres h (W chosen so the designed pentagon area equals the observed blue area per patch).  Conforming cut along
that field (face_trace.cut_split), ball faces -> BLUE inside / WHITE outside; the hand and arm are untouched.
usage: s5b_ball.py in.npz out.npz"""
import sys, json, time, itertools
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(0, "scripts")
import numpy as np, job, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from face_trace import cut_split
t0 = time.time(); info = {}
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
P = z["person"].astype(np.int8); prot = z["protect"].astype(bool); par = z["parent"].astype(np.int64)
c = V[F].mean(1); _, A = meshops.face_normals_areas(V, F); fa, fb, _ = meshops.face_adjacency(F, len(V))
bc0 = np.array([52.0, -14.0, 80.0])
k = (np.linalg.norm(c - bc0, axis=1) < 19) & np.isin(L, [job.WHITE, job.BLUE]) & (P == 1)
cen, R = bc0, 13.8
for _ in range(4):
    Q = c[k]; M = np.c_[2 * Q, np.ones(len(Q))]; s_ = np.linalg.lstsq(M, (Q ** 2).sum(1), rcond=None)[0]
    cen = s_[:3]; R = float(np.sqrt(s_[3] + cen @ cen))
    k = (np.abs(np.linalg.norm(c - cen, axis=1) - R) < 1.0) & np.isin(L, [job.WHITE, job.BLUE]) & (P == 1)
nrm_, _ = meshops.face_normals_areas(V, F)
radial = np.einsum("ij,ij->i", nrm_, (c - cen) / np.linalg.norm(c - cen, axis=1, keepdims=True))
# any person (the person map may give the back of the ball to the dad), but only faces that face out of the sphere
ball = (np.abs(np.linalg.norm(c - cen, axis=1) - R) < 1.6) & np.isin(L, [job.WHITE, job.BLUE, job.SKIN, job.ORANGE])     & (radial > 0.6)
ball &= ~((L == job.SKIN) & (np.abs(np.linalg.norm(c - cen, axis=1) - R) > 0.5))      # the hand stays skin
info["ball_by_person_mm2"] = {int(k): round(float(A[ball & (P == k)].sum()), 1) for k in (0, 1)}
info["ball_by_label_mm2"] = {int(k): round(float(A[ball & (L == k)].sum()), 1) for k in range(5)}
info["sphere"] = {"centre": cen.round(3).tolist(), "r": round(R, 3), "ball_faces": int(ball.sum()),
                  "ball_mm2": round(float(A[ball].sum()), 1)}
# observed blue patches
m = ball & (L == job.BLUE); s = m[fa] & m[fb]
n, comp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(len(F), len(F))), directed=False)
ar = np.bincount(comp[m], A[m], n); big = np.flatnonzero((ar > 8) & (ar < 150))
# 2026-12-08 final review: the back of the ball is one big texture-blue component (> 150 mm2) and was excluded as
# "jersey", so it printed texture blue with white veins.  The ball shell is now told from cloth by its normal: a ball
# face points away from the centre (radial alignment > 0.6); cloth touching the shell does not.
jersey = m & np.isin(comp, np.flatnonzero(ar >= 150)) & (radial < 0.6)
ball &= ~jersey & (radial > 0.6)
info["shell_rejected_mm2"] = round(float(A[(np.abs(np.linalg.norm(c - cen, axis=1) - R) < 1.6) & ~ball].sum()), 1)
big = np.flatnonzero((ar > 8) & (ar < 150))
obs = []
for kk in big:
    q = (comp == kk) & m; d = ((c[q] - cen) * A[q, None]).sum(0); obs.append((d / np.linalg.norm(d), float(ar[kk])))
info["patches_mm2"] = sorted([round(a, 1) for _, a in obs], reverse=True)
# canonical icosahedron
ph = (1 + 5 ** 0.5) / 2
ico = np.array([p for p in itertools.product((-1, 1), repeat=2)], float)
IV = np.concatenate([np.c_[np.zeros(4), ico[:, 0], ico[:, 1] * ph], np.c_[ico[:, 0], ico[:, 1] * ph, np.zeros(4)],
                     np.c_[ico[:, 1] * ph, np.zeros(4), ico[:, 0]]])
IV /= np.linalg.norm(IV, axis=1, keepdims=True)
G = IV @ IV.T; nb = [np.flatnonzero(np.abs(G[i] - G[i][G[i] < 0.99].max()) < 1e-6) for i in range(12)]
faces = sorted({tuple(sorted((i, j, k_))) for i in range(12) for j in nb[i] for k_ in nb[i] if j < k_ and k_ in nb[j]})
HC = np.array([IV[list(f)].sum(0) for f in faces]); HC /= np.linalg.norm(HC, axis=1, keepdims=True)


def kabsch(a, b, w):
    H = (a * w[:, None]).T @ b; U, S, Vt = np.linalg.svd(H); D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    return Vt.T @ D @ U.T


O = np.array([o for o, _ in obs]); W_ = np.array([a for _, a in obs])
best = None
for i0 in range(12):                                   # seed: biggest patch -> vertex i0, 2nd -> each neighbour
    for j0 in nb[i0]:
        if len(O) < 2:
            break
        Rm = kabsch(IV[[i0, j0]], O[:2], np.ones(2))
        for _ in range(5):
            Rv = IV @ Rm.T; idx = np.argmax(O @ Rv.T, 1)
            Rm = kabsch(IV[idx], O, W_)
        Rv = IV @ Rm.T; err = np.degrees(np.arccos(np.clip((O * Rv[np.argmax(O @ Rv.T, 1)]).sum(1), -1, 1)))
        if best is None or err.mean() < best[0]:
            best = (float(err.mean()), Rm, err)
Rm = best[1]; PV = IV @ Rm.T; HV = HC @ Rm.T
info["fit_err_deg"] = [round(float(e), 2) for e in best[2]]
hex_of = [np.flatnonzero([i in f for f in faces]) for i in range(12)]


def field(D, Wt):
    out = np.full(len(D), -9.0)
    for i in range(12):
        dp = D @ PV[i]; dh = D @ HV[hex_of[i]].T
        out = np.maximum(out, np.min(dp[:, None] - Wt * dh, 1))
    return out


rng = np.random.default_rng(0); Du = rng.normal(size=(200000, 3)); Du /= np.linalg.norm(Du, axis=1, keepdims=True)
obs_mean = float(np.mean([a for _, a in obs])); sph = 4 * np.pi * R ** 2
Ws = np.linspace(0.90, 1.10, 81)
frac = np.array([float((field(Du, w) > 0).mean()) for w in Ws])
Wt = float(Ws[int(np.argmin(np.abs(frac * sph / 12 - obs_mean)))])
blue_obs = float(A[ball & (L == job.BLUE)].sum())
info["pentagon_mm2_target"] = round(obs_mean, 1)
info["W"] = Wt; info["blue_mm2_observed"] = round(blue_obs, 1)
vb = np.zeros(len(V), bool); vb[F[ball].ravel()] = True
Dv = V[vb] - cen; Dv /= np.linalg.norm(Dv, axis=1, keepdims=True)
sv = np.full(len(V), np.nan); sv[vb] = field(Dv, Wt)
pv = np.zeros(len(V), bool); pv[F[~ball].ravel()] = True; sv[pv] = np.nan   # never cut into the hand / arm border
V, F, (L, par, prot, P, ballf), ncut = cut_split(V, F, sv, [L, par, prot, P, ball])
c = V[F].mean(1); _, A = meshops.face_normals_areas(V, F)
D = c[ballf] - cen; D /= np.linalg.norm(D, axis=1, keepdims=True)
L[ballf] = np.where(field(D, Wt) > 0, job.BLUE, job.WHITE); prot[ballf] = True
# seam-groove faces of the shell (radial 0.2..0.6, within 1.0 mm of the sphere) kept texture blue/white specks on the
# white (render y120 / y180): they take the design colour too
dist = np.linalg.norm(c - cen, axis=1); Dn = (c - cen) / dist[:, None]
nrm2, _ = meshops.face_normals_areas(V, F); rad2 = np.einsum("ij,ij->i", nrm2, Dn)
groove = ~ballf & (np.abs(dist - R) < 1.0) & (rad2 > 0.2) & np.isin(L, [job.WHITE, job.BLUE]) & ~prot
L[groove] = np.where(field(Dn[groove], Wt) > 0, job.BLUE, job.WHITE); prot[groove] = True
info["groove_faces_mm2"] = round(float(A[groove].sum()), 2)
info["cut_faces"] = int(ncut); info["blue_mm2_designed"] = round(float(A[ballf & (L == job.BLUE)].sum()), 1)
z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), protect=prot, person=P,
         parent=par.astype(np.int32))
np.savez(sys.argv[2], **z)
info["seconds"] = round(time.time() - t0, 1)
print(json.dumps(info, indent=1))
json.dump(info, open(sys.argv[2].replace(".npz", ".json"), "w"), indent=1)
