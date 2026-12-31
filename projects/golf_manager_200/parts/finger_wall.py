"""finger_wall.py IN.npz OUT.npz MM : the fingers in front of the club's grip are the wall of its hole (about 3.2 mm): their OUTSIDE grows by MM (0.3 = not visible), smooth to nothing at the borders; the hole for the grip and the paint stay as they are"""
import sys; import numpy as np; from scipy.spatial import cKDTree
z=np.load(sys.argv[1]); v,f,l=z['v'].astype(float),z['f'].astype(np.int64),z['l']; d=float(sys.argv[3]); N=np.zeros_like(v); n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
for k in range(3): np.add.at(N,f[:,k],n)
N/=np.maximum(np.linalg.norm(N,axis=1),1e-12)[:,None]; a0,a1=np.array([25.81,-10.98,57.]),np.array([24.99,-11.18,83.]); ax=(a1-a0)/(a1-a0)[2]; c=a0+(v[:,2]-57.)[:,None]*ax; r=np.hypot(v[:,0]-c[:,0],v[:,1]-c[:,1])
S=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1)); w=S((v[:,2]-74.)/1.)*S((86.-v[:,2])/3.)*S((v[:,0]-20.5)/1.)*S((32.5-v[:,0])/1.)*S((-9.4-v[:,1])/1.2)*S((r-3.36)/.5)*(v[:,1]>-18.5)
for _ in range(2):      # smooth normals, so nails and grooves keep their shape
    s=np.flatnonzero(w>0); t=cKDTree(v[s]); q=t.query_ball_point(v[s],.6); N[s]=[N[s[i]].mean(0) for i in q]; N[s]/=np.maximum(np.linalg.norm(N[s],axis=1),1e-9)[:,None]
u=v+N*(w*d)[:,None]; print('moved',int((w>.01).sum()),'points, most %.2f mm, lowest point %.2f'%((w*d).max(),u[w>0][:,2].min())); hole=(r<3.36)&(v[:,2]>73.5)&(v[:,2]<84.5)&(v[:,1]<-8.9); print('hole points moved',int((np.abs(u-v)[hole].max(1)>1e-9).sum())); np.savez(sys.argv[2],v=u.astype(np.float32),f=z['f'],l=l)
