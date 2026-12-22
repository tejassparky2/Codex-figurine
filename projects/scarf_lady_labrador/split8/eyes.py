"""eyes.py MESH OUT.jpg : both eyes seen straight on (each along its own iris normal), black iris disc fitted as a circle; prints width / height / visible area of the black disc and of the white, per eye."""
import sys; import numpy as np, cv2; sys.path[:0] = ['.', 'scripts']; from qa_az import render as RD
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
z = np.load(sys.argv[1]); V, F, L = z['v'].astype(float), z['f'], z['l']; C = V[F].mean(1); N = np.cross(V[F[:,1]]-V[F[:,0]], V[F[:,2]]-V[F[:,0]]); A = np.linalg.norm(N,axis=1)/2; N /= 2*A[:,None]+1e-15
w = np.flatnonzero((L == 2) & (C[:,2] > 116) & (C[:,2] < 126) & (C[:,1] < -30) & (A > 0)); R = RD.EmbreeIds(V, F); ims = []; keep = {}
from scipy.cluster.vq import kmeans2
cen = kmeans2(C[w], 2, seed=1, minit='++')[0]; cen = cen[np.argsort(cen[:,0])]
PAL = np.array([[230,186,168],[48,48,54],[255,255,255],[1,56,155],[255,204,51],[140,151,157],[215,202,171],[241,179,192]], float)
fr = []
for c in cen:
    q = w[np.linalg.norm(C[w]-c, axis=1) < 3.]; n = (N[q]*A[q][:,None]).sum(0); fr.append((n/np.linalg.norm(n), (C[q]*A[q][:,None]).sum(0)/A[q].sum()))
FACE = np.array([.33, -.88, -.33]); FACE /= np.linalg.norm(FACE)      # fixed: square to the line between the eyes, both ears equally visible
print('face direction', FACE.round(3), 'each eye turned', [round(float(np.degrees(np.arccos(f[0]@FACE))),1) for f in fr], 'deg')     # one shared direction: equal circles look equal
for k, c in enumerate(cen):
    n = FACE; c = fr[k][1]; d = -n; r = np.cross(d, [0,0,1.]); r /= np.linalg.norm(r); u = np.cross(r, d); H, S = 2.6, 900
    g = (np.arange(S)+.5)/S*2-1; X, Y = np.meshgrid(g*H, -g*H); o = c + X[...,None]*r + Y[...,None]*u - 6*d; i, t = R.cast(o.reshape(-1,3), np.broadcast_to(d,(S*S,3)).copy()); i = i.reshape(S,S); l = np.where(i >= 0, L[i], 0); px = (2*H/S)**2
    keep.update({f'eye{k}': (o + np.asarray(t).reshape(S,S)[...,None]*d).astype('f4'), f'eye{k}_i': i.astype('i4'), f'fr{k}': np.array([c, n, r, u])})
    wm = (l == 2).astype('u1'); blk = (l == 1).astype('u1')
    hull = cv2.convexHull(np.argwhere(wm)[:, ::-1].astype(np.int32)); hm = np.zeros((S,S),'u1'); cv2.fillPoly(hm, [hull], 1); iris = cv2.morphologyEx(blk & hm, cv2.MORPH_OPEN, np.ones((41,41),'u1')); nn, lab, st, cc = cv2.connectedComponentsWithStats(iris); j = 1+int(np.argmax(st[1:,4])); m = (lab == j).astype('u1')
    # circle through the part of the disc rim that touches white
    e = np.argwhere(cv2.dilate(wm, np.ones((5,5),'u1')) & m)[:, ::-1].astype(float); M = np.c_[e*2, np.ones(len(e))]; s = np.linalg.lstsq(M, (e**2).sum(1), rcond=None)[0]; rad = np.sqrt(s[2]+s[0]**2+s[1]**2)*2*H/S
    print(f"eye {k} at {c.round(1)} normal {n.round(2)}: black disc fitted diameter {2*rad:.2f} mm, visible width {st[j,2]*2*H/S:.2f} height {st[j,3]*2*H/S:.2f} area {m.sum()*px:.2f} mm2 | white {wm.sum()*px:.2f} mm2, opening height {(np.ptp(np.argwhere(wm)[:,0])+1)*2*H/S:.2f} width {(np.ptp(np.argwhere(wm)[:,1])+1)*2*H/S:.2f}")
    im = PAL[l]*(np.clip(N[i]@-d,0,1)*.5+.5)[...,None]; im = im[...,::-1].astype('u1').copy(); cv2.circle(im, (int(s[0]),int(s[1])), int(rad/(2*H/S)), (0,0,255), 2); cl = np.full((S,S,3), 1.)*(np.clip(N[i]@(-d*.6+.6*u-.4*r),0,1)*230)[...,None]; keep[f'c{k}'] = np.array([(s[0]+.5)/S*2*H-H, H-(s[1]+.5)/S*2*H, rad]); ims.append(np.hstack([im, cl.astype('u1')]))
cv2.imwrite(sys.argv[2], cv2.resize(np.vstack(ims), None, fx=.7, fy=.7, interpolation=cv2.INTER_AREA))
np.savez(sys.argv[2]+'.npz', **keep)
