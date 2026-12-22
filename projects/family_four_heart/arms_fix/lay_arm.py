"""which way up to print the boy's arm: no support on the side that shows (from behind), least support on the hidden side"""
import numpy as np, arm_pieces as A
from scipy.spatial import cKDTree
z=np.load(A.O/'boy_arm.npz'); V=z['v'].astype(float); F=z['f'].astype(int); n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); a=np.linalg.norm(n,axis=1); n/=a[:,None]+1e-15; a/=2; C=V[F].mean(1)
S=np.concatenate([p[0][np.random.default_rng(0).permutation(len(p[0]))[:400000]] for p in (A.PARTS['dad'],A.PARTS['boy'])]); hid=cKDTree(S).query(C,workers=-1)[0]<.9; print('area visible %.0f hidden %.0f mm2'%(a[~hid].sum(),a[hid].sum()))
R=[]
for el in range(-90,91,10):
    for az in range(0,360,10):
        e,t=np.radians([el,az]); d=np.array([np.cos(e)*np.cos(t),np.cos(e)*np.sin(t),np.sin(e)]); h=C@d; low=h<h.min()+.4; ov=(n@d<-.77)&~low; R.append((a[ov&~hid].sum(),a[ov&hid].sum(),a[low&(n@d<-.9)].sum(),np.ptp(V@d),el,az))
R=np.array(R); o=np.argsort(R[:,0]*4+R[:,1]+R[:,3]*2)
for r in R[o[:12]]: print('visible %.1f hidden %.1f plate %.1f height %.1f el %d az %d'%tuple(r))
print('--- visible side up'); 
for r in R:
    if r[4] in (-20,-10,0,10,20,30) and 60<=r[5]<=120 and r[5]%20==0: print('visible %.1f hidden %.1f plate %.1f height %.1f el %d az %d'%tuple(r))
