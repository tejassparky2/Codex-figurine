"""tilak.py IN OUT : the forehead line of the customer's picture (about 1 x 4.6 mm there), painted FLAT in gold: a slim drop, round below, thinner on top.  Gold is loaded at this height anyway."""
import sys; from pathlib import Path; R=Path(__file__).resolve().parents[3]; sys.path[:0]=[str(R),str(R/'scripts')]
import numpy as np, npz_store, face_trace as FT
z=dict(np.load(sys.argv[1])); V,F,L=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(np.int16); pr=z['protect'].astype(bool); X0,Z0,Z1,W0,W1=-.45,95.0,99.6,.62,.38
n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-15; vis=np.zeros(len(V),bool); q=(n[:,1]<-.3)&(V[F][:,:,2].mean(1)>93)&(V[F][:,:,2].mean(1)<102)&(abs(V[F][:,:,0].mean(1)-X0)<3)&(L==0); vis[F[q].ravel()]=True
def f(P): t=np.clip((P[:,2]-Z0)/(Z1-Z0),0,1); return np.hypot(P[:,0]-X0,P[:,2]-(Z0+t*(Z1-Z0)))-(W0+t*(W1-W0))
s=np.full(len(V),np.nan); s[vis]=f(V[vis]); V,F,(L,pr),k=FT.cut_split(V,F,s,[L,pr]); c=V[F].mean(1); n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); m=(f(c)<0)&(n[:,1]<0)&(L==0)&(c[:,1]<-5); A=np.linalg.norm(n,axis=1)/2
L[m]=3; pr[(f(c)<.3)&(c[:,1]<-5)&np.isin(L,(0,3))&(c[:,2]>90)]=True; print('tilak',round(A[m].sum(),2),'mm2',k,'faces cut'); z.update(v=V.astype(np.float32),f=F.astype(np.int32),l=L,protect=pr); np.savez(sys.argv[2],**z)
