"""arm1.py IN OUT : step 1, the white band on the right arm -> bare smooth arm (biharmonic fill), and a flat map (LSCM) of the arm skin; saves band outline in the map."""
import sys, numpy as np, scipy.sparse as S, scipy.sparse.linalg as SL
from scipy.sparse.csgraph import connected_components, dijkstra
z=np.load(sys.argv[1]); V,F,L,cap=z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int),z["cap"].astype(bool); c=V[F].mean(1)
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); fi=np.tile(np.arange(len(F)),3); o=np.lexsort((e[:,1],e[:,0])); e=e[o]; fi=fi[o]; s=(e[1:]==e[:-1]).all(1); A,B=fi[:-1][s],fi[1:][s]
m=L==3; k=m[A]&m[B]; _,cc=connected_components(S.coo_matrix((np.ones(k.sum()),(A[k],B[k])),shape=(len(F),)*2),directed=False)
w=np.flatnonzero(m&(c[:,0]<-14)&(c[:,2]>78)&(c[:,2]<100)&(c[:,1]<8)); ids,ct=np.unique(cc[w],return_counts=True); band=cc==ids[ct.argmax()]; band&=m; print("band faces",band.sum(),c[band].min(0).round(1),c[band].max(0).round(1))
ue=np.unique(e,axis=0); ln=np.linalg.norm(V[ue[:,0]]-V[ue[:,1]],axis=1); G=S.coo_matrix((ln,(ue[:,0],ue[:,1])),shape=(len(V),)*2).tocsr(); bv=np.unique(F[band]); d=dijkstra(G,directed=False,indices=bv,min_only=True,limit=14.0)
def cot(V,F):
    I=[];J=[];W=[]
    for a in range(3):
        i,j,k=F[:,a],F[:,(a+1)%3],F[:,(a+2)%3]; u=V[i]-V[k]; v=V[j]-V[k]; x=(u*v).sum(1)/np.maximum(np.linalg.norm(np.cross(u,v),axis=1),1e-9); x=np.clip(x,0.02,20)/2; I+= [i,j];J+=[j,i];W+=[x,x]
    W=S.coo_matrix((np.concatenate(W),(np.concatenate(I),np.concatenate(J)))).tocsr(); return S.diags(np.asarray(W.sum(1)).ravel())-W
near=np.flatnonzero(d<3.0); mp=np.full(len(V),-1); mp[near]=np.arange(len(near)); Fn=mp[F[(mp[F]>=0).all(1)]]; P=V[near]; Lc=cot(P,Fn); ar=np.zeros(len(P)); a=np.linalg.norm(np.cross(P[Fn[:,1]]-P[Fn[:,0]],P[Fn[:,2]]-P[Fn[:,0]]),axis=1)/6; [np.add.at(ar,Fn[:,q],a) for q in range(3)]
Q=Lc@S.diags(1/np.maximum(ar,1e-7))@Lc; free=d[near]<0.55; fr=np.flatnonzero(free); fx=np.flatnonzero(~free); X=SL.splu(Q[fr][:,fr].tocsc()); V2=V.copy(); V2[near[fr]]=X.solve(-(Q[fr][:,fx]@P[fx])); print("pad height mm p50/p95/max",np.percentile(np.linalg.norm(V2[near[fr]]-P[fr],axis=1),(50,95,100)).round(3))
L2=L.copy(); L2[band]=0
# flat map of the skin round the band
fs=np.flatnonzero((d[F]<12).all(1)&(L2==0)&~cap); k=np.isin(A,fs)&np.isin(B,fs); _,q=connected_components(S.coo_matrix((np.ones(k.sum()),(A[k],B[k])),shape=(len(F),)*2),directed=False); r=q[np.flatnonzero(band)[0]]; fs=fs[q[fs]==r]; pv,inv=np.unique(F[fs],return_inverse=True); T=inv.reshape(-1,3); P=V2[pv]; n=len(pv); print("patch verts",n)
x=P[T[:,1]]-P[T[:,0]]; y=P[T[:,2]]-P[T[:,0]]; l1=np.linalg.norm(x,axis=1); ex=x/l1[:,None]; nn=np.cross(x,y); A2=np.linalg.norm(nn,axis=1); ey=np.cross(nn/A2[:,None],ex); z1=l1+0j; z2=(y*ex).sum(1)+1j*(y*ey).sum(1); W=np.stack([z2-z1,-z2,z1+0j],1)/np.sqrt(A2)[:,None]
M=S.coo_matrix((W.ravel(),(np.repeat(np.arange(len(T)),3),T.ravel())),shape=(len(T),n)).tocsr(); bp=np.flatnonzero(np.isin(pv,bv)); hi=bp[P[bp,2].argmax()]; lo=bp[P[bp,2].argmin()]; pin=np.array([lo,hi]); fr=np.setdiff1d(np.arange(n),pin); zp=np.array([0,1j*np.linalg.norm(P[hi]-P[lo])]); Mf=M[:,fr]; H=(Mf.conj().T@Mf).tocsc(); u=np.zeros(n,complex); u[pin]=zp; u[fr]=SL.splu(H).solve(-(Mf.conj().T@(M[:,pin]@zp))); UV=np.c_[u.real,u.imag]
g=np.linalg.norm(UV[T[:,1]]-UV[T[:,0]],axis=1)/l1; inb=np.isin(fs,np.flatnonzero(band)); UV/=np.median(g[inb]); g/=np.median(g[inb]); print("map stretch on band p5/p95",np.percentile(g[inb],(5,95)).round(3),"all",np.percentile(g,(2,50,98)).round(3))
np.savez(sys.argv[2],v=V2,f=F,l=L2,cap=cap,pv=pv,T=T,uv=UV,band=inb)
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; fig=plt.figure(figsize=(9,11)); cu=UV[T].mean(1); plt.scatter(*cu[::5].T,s=1,c=P[T].mean(1)[::5,1],cmap="viridis"); plt.colorbar(label="y"); plt.scatter(*cu[inb][::3].T,s=1,c="r"); plt.axis("equal"); plt.grid(); plt.savefig("edge/arm_uv.png",dpi=80)
