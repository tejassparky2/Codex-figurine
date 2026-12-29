"""lay_scan.py : how should each head lie on the plate?  For every tilt about X: height, area that needs support (steeper than 45 deg), split into face skin / other colours that are seen / hidden (neck hole, back of the cape), and support height"""
import sys, numpy as np, trimesh
from concurrent.futures import ThreadPoolExecutor
D='projects/couple_remote_bag/heads/w/'; C={'w':(-21.,1.2),'m':(27.3,5.)}
def run(j):
    k,t=j; z=np.load(D+k+'_head.npz'); v,f,l,new=z['v'],z['f'],z['l'].astype(int),z['new']; a=np.radians(t); R=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]); V=v@R.T; V[:,2]-=V[:,2].min(); T=V[f]; n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); A=np.linalg.norm(n,axis=1)/2; nz=n[:,2]/np.maximum(2*A,1e-12); c=T.mean(1); o=v[f].mean(1); need=(nz<-.72)&(c[:,2]>.4)
    r=np.hypot(o[:,0]-C[k][0],o[:,1]-C[k][1]); hole=new|(r<9.8)&(o[:,2]<(100 if k=='w' else 121)); skin=(l==0)&~hole; hair=(l!=0)&~hole
    return f"{k} tilt {t:4d}: high {V[:,2].max():5.1f} | support on skin {A[need&skin].sum():6.1f}  hair/lips/teeth {A[need&hair].sum():6.1f}  hidden {A[need&hole].sum():6.1f} mm2 | support volume ~{(A[need]*-nz[need]*c[need,2]).sum()/1000:5.1f} cm3 | foot {A[(c[:,2]<.4)].sum():5.1f}"
with ThreadPoolExecutor(6) as E: print('\n'.join(E.map(run,[(k,t) for k in 'wm' for t in (0,-15,-30,-45,-60,-75,-90)])))
