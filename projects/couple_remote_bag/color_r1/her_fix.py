"""her_fix.py : small bumps, turned triangles and dents that the smoothing left on her face (h1 -> h2)"""
import sys; sys.path[:0]=['scripts']
import numpy as np, npz_store, scipy.sparse as sp
from scipy.spatial import cKDTree
S='projects/couple_remote_bag/color_r1/'; z=dict(np.load(S+'work/h1.npz')); V,F,L=z['v'].astype(float),z['f'].astype(np.int64),z['l']; K=np.load(S+'f2/points.npz'); P=lambda n,x,y:K[n+'_p'][y,x]
c=V[F].mean(1); reg=(c[:,1]<-8)&(c[:,2]>78)&(c[:,2]<105)&(c[:,0]<-9)&(c[:,0]>-38); q=np.flatnonzero(reg); vi=np.unique(F[q]); m=np.full(len(V),-1); m[vi]=np.arange(len(vi)); f=m[F[q]]; e=np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]; A=sp.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(len(vi),)*2).tocsr(); A.data[:]=1; deg=np.asarray(A.sum(1)).ravel()
X=V[vi].copy(); start=X.copy(); full=np.bincount(F.ravel(),minlength=len(V))[vi]==np.bincount(f.ravel(),minlength=len(vi))
spots=[(P('browL',52,430),.8),(P('mouth',492,262),.7),(P('mouth',492,300),.6),(P('eyeR',425,272),.9),(P('eyeR',400,250),.5)]
for rnd in range(6):
    n=np.cross(X[f[:,1]]-X[f[:,0]],X[f[:,2]]-X[f[:,0]]); a=np.linalg.norm(n,axis=1); n/=np.maximum(a,1e-12)[:,None]; C=X[f].mean(1); vn=np.stack([np.bincount(f.ravel(),np.repeat(n[:,i]*a,3),len(vi)) for i in range(3)],1); B=A@(A@vn)+vn; B/=np.maximum(np.linalg.norm(B,axis=1),1e-12)[:,None]; bad=(n*B[f].mean(1)).sum(1)<.35; skin=np.isin(L[q],(0,1)); bad&=skin&~((np.abs(C[:,1]+13)<0)); bv=np.unique(f[bad]); w=np.zeros(len(vi))
    for p,r in spots: d=np.linalg.norm(X-p,axis=1); w=np.maximum(w,np.clip(1.4-d/r,0,1))
    if len(bv): w=np.maximum(w,np.clip(1.3-cKDTree(X[bv]).query(X)[0]/.22,0,1))
    keep=np.zeros(len(vi),bool); keep[np.unique(f[np.isin(L[q],(2,5))])]=True; hb=(L[q]==1)&np.all([np.linalg.norm(C-x,axis=1)>y for x,y in (([-31.8,-15.1,96.8],3.6),([-20.3,-16.2,99.2],4.),([-30.8,-14,93.6],3.4),([-19.6,-15.2,96.],3.2))],axis=0); hv=np.unique(f[hb]); keep|=cKDTree(X[hv]).query(X)[0]<.5; w[keep|~full]=0
    eye=(np.linalg.norm(X-[-30.8,-13.6,93.4],axis=1)<2.6)|(np.linalg.norm(X-[-20.2,-14.8,95.4],axis=1)<2.4); w[eye]=0
    for p,r in spots[3:]: d=np.linalg.norm(X-p,axis=1); g=np.clip(1.4-d/r,0,1); g[keep|~full]=0; w=np.maximum(w,g)
    print('round',rnd,'turned triangles',int(bad.sum()))
    for k in range(25): X+=(w*.5)[:,None]*(A@X/deg[:,None]-X)
print('largest move',np.linalg.norm(X-start,axis=1).max().round(2)); V[vi]=X; z['v']=V.astype(np.float32); np.savez(S+'work/h2.npz',**z)
