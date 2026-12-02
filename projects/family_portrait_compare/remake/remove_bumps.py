"""Customer #00025 (owner, 2026-11-19): keep Tripo A (from v2 art) but remove the raised bindi, kaala tika and moles.
Per bump (measured front-view x, z; radius R mm):
 1. local frame: p0 = front-most hit at (x, z); n = mean normal of the skin annulus R..R+1.6 mm around p0;
 2. fit a quadratic height field h(u, v) along n to the annulus vertices (the undisturbed skin);
 3. patch = faces connected to the seed whose centroids lie within R of the bump axis (a cylinder, so the dot's
    sides and undercut are included) and within 2.5 mm of the fitted skin;
 4. Tutte embedding: patch-interior vertices get (u, v) by solving the uniform Laplacian with the boundary fixed
    (fold-free), then are placed ON the fitted skin: p = origin + u t1 + v t2 + h(u, v) n.
Topology and face order are unchanged (face colours 'rgb' still mark where to paint the dots flat).
In: tripoA_raw.npz  Out: tripoA_nobumps.npz, bump_patches.npy, bump_report.txt"""
import numpy as np, trimesh
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve
z = np.load('tripoA_raw.npz'); V0, F, rgb = z['v'], z['f'], z['rgb']; V = V0.copy()
m = trimesh.Trimesh(V0, F, process=False); c = m.triangles_center; fn = m.face_normals; n_f = len(F)
BUMPS = [('mother bindi', 19.77, 120.23, 1.4), ('baby forehead dot', 38.25, 80.2, 1.3),
         ('baby cheek dot (his left)', 49.56, 67.44, 1.1), ('baby cheek dot (his right)', 29.8, 63.9, 1.1)]
a, b = m.face_adjacency.T; allp = np.zeros(n_f, bool); lines = []
E = np.unique(np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1), axis=0)
for name, x, zz, R in BUMPS:
    loc, ri, ti = m.ray.intersects_location([[x, -300., zz]], [[0, 1., 0]], multiple_hits=False); p0 = loc[0]; seed = ti[0]
    d0 = np.linalg.norm(c - p0, axis=1)
    ann = (d0 > R + 0.3) & (d0 < R + 1.9) & (fn[:, 1] < 0)
    nrm = fn[ann].mean(0); nrm /= np.linalg.norm(nrm); nrm = -nrm if nrm[1] > 0 else nrm   # outward (front, -y)
    t1 = np.cross(nrm, [0, 0, 1.]); t1 /= np.linalg.norm(t1); t2 = np.cross(nrm, t1)
    def uvh(P): q = P - p0; return q @ t1, q @ t2, q @ nrm
    va = np.unique(F[ann]); u, v, h = uvh(V0[va])
    A = np.c_[np.ones_like(u), u, v, u*u, u*v, v*v]; coef = np.linalg.lstsq(A, h, rcond=None)[0]
    H = lambda u, v: np.c_[np.ones_like(u), u, v, u*u, u*v, v*v] @ coef
    resid = np.abs(A @ coef - h)
    cu, cv, ch = uvh(c); axial = np.hypot(cu, cv)
    near = (axial < R) & (ch - H(cu, cv) < 2.5) & (ch - H(cu, cv) > -0.6) & (d0 < R + 3)
    e = near[a] & near[b]; nc, cc = connected_components(coo_matrix((np.ones(e.sum()), (a[e], b[e])), shape=(n_f, n_f)), directed=False)
    patch = near & (cc == cc[seed])
    vin = np.unique(F[patch]); vout = np.unique(F[~patch]); free = np.setdiff1d(vin, vout); bnd = np.setdiff1d(vin, free)
    idx = -np.ones(len(V), int); idx[vin] = np.arange(len(vin)); EP = E[(idx[E[:, 0]] >= 0) & (idx[E[:, 1]] >= 0)]
    k = len(vin); Adj = csr_matrix((np.ones(2*len(EP)), (np.r_[idx[EP[:, 0]], idx[EP[:, 1]]], np.r_[idx[EP[:, 1]], idx[EP[:, 0]]])), shape=(k, k))
    deg = np.asarray(Adj.sum(1)).ravel(); Lm = (csr_matrix(np.diag(deg)) if k < 0 else None)
    from scipy.sparse import diags
    Lm = (diags(deg) - Adj).tocsr()
    fi, bi = idx[free], idx[bnd]; ub, vb, _ = uvh(V0[bnd])
    M = Lm[fi][:, fi].tocsc(); Bm = Lm[fi][:, bi]
    uf = spsolve(M, -(Bm @ ub)); vf = spsolve(M, -(Bm @ vb))
    newp = p0 + np.outer(uf, t1) + np.outer(vf, t2) + np.outer(H(uf, vf), nrm)
    mv = np.linalg.norm(newp - V0[free], axis=1); V[free] = newp
    # boundary step: how far the boundary vertices sit off the fitted skin (should be ~0)
    _, _, hb = uvh(V0[bnd]); step = np.abs(hb - H(ub, vb))
    lines.append(f'{name}: p0 ({p0[0]:.2f}, {p0[1]:.2f}, {p0[2]:.2f}), R {R} mm, {int(patch.sum())} faces, {len(free)} vertices; '
                 f'max move {mv.max():.3f} mm (bump height); skin fit residual median {np.median(resid):.3f} mm; '
                 f'boundary off-fit max {step.max():.3f} mm')
    allp |= patch
t = trimesh.Trimesh(V, F, process=False)
# fold check: patch face normals vs the original surrounding orientation
fn2 = t.face_normals; flipped = allp & ((fn2 * fn).sum(1) < -0.2)
lines.append(f'watertight {t.is_watertight}; patch faces now facing backwards: {int(flipped.sum())}')
import pymeshlab as ml
for nm, VV in (('before', V0), ('after', V)):
    ms = ml.MeshSet(); ms.add_mesh(ml.Mesh(vertex_matrix=VV, face_matrix=F)); ms.compute_selection_by_self_intersections_per_face()
    lines.append(f'self-intersecting faces {nm}: {int(ms.current_mesh().face_selection_array().sum())}')
print('\n'.join(lines)); open('bump_report.txt', 'w').write('\n'.join(lines) + '\n')
np.save('bump_patches.npy', allp); np.savez('tripoA_nobumps.npz', v=V, f=F, rgb=rgb)
