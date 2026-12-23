"""zoom.py OUT.jpg MESH name:yaw,elev:x,y,z:half ... : flat orthographic close-ups, paint | clay, with a 0.5 mm-tick frame, and saves the 3D point of every pixel (OUT.npz) so a spot can be picked by pixel."""
import sys; import numpy as np, cv2; sys.path[:0] = ['.', 'scripts']; from qa_az import render as RD
PAL = np.array([[230,186,168],[48,48,54],[255,255,255],[1,56,155],[255,204,51],[140,151,157],[215,202,171],[241,179,192]], float)
z = np.load(sys.argv[2]); V, F, L = z['v'].astype(float), z['f'], z['l']; R = RD.EmbreeIds(V, F); N = np.cross(V[F[:,1]]-V[F[:,0]], V[F[:,2]]-V[F[:,0]]); N /= np.linalg.norm(N, axis=1)[:,None]+1e-12
S = 1100; rows = []; keep = {}
for a in sys.argv[3:]:
    n, ye, c, h = a.split(':'); y, e = [np.radians(float(q)) for q in ye.split(',')]; y = -y; c = np.array([float(q) for q in c.split(',')]); h = float(h)
    d = np.array([-np.sin(y)*np.cos(e), np.cos(y)*np.cos(e), -np.sin(e)]); r = np.array([np.cos(y), np.sin(y), 0]); u = np.cross(r, d)      # yaw 0 = from the front (-y), yaw as in quick_render.py
    g = (np.arange(S)+.5)/S*2-1; X, Y = np.meshgrid(g*h, -g*h); o = c + X[...,None]*r + Y[...,None]*u - 200*d
    i, t = R.cast(o.reshape(-1,3), np.broadcast_to(d, (S*S,3)).copy()); i = i.reshape(S,S); t = np.asarray(t).reshape(S,S); p = o + t[...,None]*d; ok = i >= 0
    sh = np.clip(np.abs(N[i] @ -d), 0, 1)*.6+.4; im = np.full((S,S,3), 255.); im[ok] = (PAL[L[i]]*sh[...,None])[ok]; cl = np.full((S,S,3), 255.); cl[ok] = (np.array([200.]*3)*(np.clip(N[i]@(-d+.5*u-.4*r),0,1.3)*.7+.15)[...,None])[ok]
    im = np.clip(im,0,255).astype('u1')[..., ::-1].copy(); cl = np.clip(cl,0,255).astype('u1')[..., ::-1].copy(); cv2.putText(im, n, (6,18), 0, .6, (0,0,255), 2)
    for k in range(0, S, 64): cv2.line(im, (k,0), (k,6), (0,0,255), 1); cv2.line(im, (0,k), (6,k), (0,0,255), 1)
    rows.append(np.hstack([im, cl])); keep[n] = p.astype('f4'); keep[n+'_i'] = i.astype('i4')
if len(rows) % 2: rows.append(np.full_like(rows[0], 255))
cv2.imwrite(sys.argv[1], np.vstack([np.hstack(rows[k:k+2]) for k in range(0, len(rows), 2)])); np.savez(sys.argv[1]+'.npz', **keep)
