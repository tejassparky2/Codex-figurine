"""h_iris.py IN.npz OUT.npz DIAMETER : both pupils = the SAME circle (owner 2026-12-22 "both eyes pupils must be same size").
1 old black discs -> white, 2 the underside of the lash -> black down to the fold of the eyeball (fold_pick graph cut), 3 one exact circle of DIAMETER mm per eye, cut into the triangles, seen along that eye's own normal."""
import subprocess, sys; import numpy as np; sys.path[:0] = ['.', 'scripts']; import face_trace as FT
src, dst, D = sys.argv[1], sys.argv[2], float(sys.argv[3]); O = 'projects/scarf_lady_labrador/split8/'; PY = sys.executable; tmp = O + '_iris.npz'
subprocess.run([PY, O+'eyes.py', src, O+'eyes0.jpg'], check=True); W = np.load(O+'eyes0.jpg.npz'); z = dict(np.load(src)); V, F, L = z['v'].astype(float), z['f'], z['l'].copy(); C = V[F].mean(1); N = np.cross(V[F[:,1]]-V[F[:,0]], V[F[:,2]]-V[F[:,0]]); N /= np.linalg.norm(N,axis=1)[:,None]+1e-15
def uv(k, P): c, n, r, u = W[f'fr{k}']; q = P - c; return q @ r, q @ u, q @ n
S = 900; H = 2.6; yy, xx = np.mgrid[0:S, 0:S]; gx = (xx+.5)/S*2*H-H; gy = H-(yy+.5)/S*2*H
for k in (0, 1):
    cx, cy, rad = W[f'c{k}']; i = W[f'eye{k}_i']; m = (np.hypot(gx-cx, gy-cy) < rad+.12) & (i >= 0); x, y, h = uv(k, C); near = np.flatnonzero((np.hypot(x-cx, y-cy) < rad+.12) & (np.abs(h) < 1.2)); ids = np.unique(i[m]); hid = near[(L[near] == 1)]
    # the disc = black faces inside the old circle that lie on the eyeball (same height as the white round it), not on the lash standing proud
    w = np.flatnonzero((L == 2) & (np.hypot(x, y) < 2.6) & (np.abs(h) < 1.2)); A = np.c_[x[w], y[w], x[w]**2, y[w]**2, x[w]*y[w], np.ones(len(w))]; co = np.linalg.lstsq(A, h[w], rcond=None)[0]
    for _ in range(4): r0 = h[w]-A@co; g = np.abs(r0) < 2*np.median(np.abs(r0))+.01; co = np.linalg.lstsq(A[g], h[w][g], rcond=None)[0]
    f = lambda X, Y: np.c_[X, Y, X**2, Y**2, X*Y, np.ones(len(X))] @ co
    d = hid[np.abs(h[hid]-f(x[hid], y[hid])) < .12]; L[d] = 2; print('eye', k, 'old disc faces -> white', len(d))
z['l'] = L; np.savez(tmp, **z)
subprocess.run([PY, 'scripts/fold_pick.py', tmp, tmp, O+'eyes0.jpg.npz', *sys.argv[4:]], check=True)
z = dict(np.load(tmp)); V, F, L = z['v'].astype(float), z['f'], z['l']; keys = [k for k in z if k not in ('v','f') and getattr(z[k],'shape',()) and len(z[k]) == len(F)]; ex = [z[k] for k in keys]
for k in (0, 1):
    cx, cy, _ = W[f'c{k}']; x, y, h = uv(k, V); s = np.where(np.abs(h) < 1.6, np.hypot(x-cx, y-cy)-D/2, 5.); s = np.where(np.abs(s) < 2e-4, 2e-4, s); nv0 = len(V); fz = np.flatnonzero(np.hypot(x-cx, y-cy) > D/2+1.5)
    out = FT.cut_split(V, F, s, ex, freeze_verts=fz) if 'freeze_verts' in FT.cut_split.__code__.co_varnames else FT.cut_split(V, F, s, ex); V, F, ex = out[0], out[1], list(out[2]); L = ex[keys.index('l')]
    x, y, h = uv(k, V[F].mean(1)); L[(L == 2) & (np.hypot(x-cx, y-cy) < D/2) & (np.abs(h) < 1.6)] = 1
z.update(v=V.astype(z['v'].dtype), f=F, **dict(zip(keys, ex))); np.savez(dst, **z); e = np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); print('faces', len(F), 'open edges', int((np.unique(e[:,0].astype('i8')*len(V)+e[:,1], return_counts=True)[1] != 2).sum()))
subprocess.run([PY, O+'eyes.py', dst, O+'eyes.jpg'], check=True)
