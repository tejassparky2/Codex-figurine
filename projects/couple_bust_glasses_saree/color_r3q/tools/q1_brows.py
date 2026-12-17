"""q1_brows.py IN.npz OUT.npz : owner 2026-12-18 (circles on both her brows): "Why her eyebrows goes out of sclup if that for matching art you should smooth and clean those clay".
1 the clay hair lines round each painted brow are smoothed away (height field in the brow's own frame, biharmonic with a weak data term: ripples under ~3 mm go, the brow bone stays; faded out before the lid);
2 each brow = ONE smooth outline fitted to the approved paint: round inner end, tapered tail, conforming cut;  3 bindi 2.2 mm round (1.1 mm smeared on the saree bride print)."""
import sys; sys.path[:0]=["scripts","scripts/auto","."]
import numpy as np, scipy.sparse as sp; from scipy.sparse.linalg import spsolve; from scipy.interpolate import LinearNDInterpolator; from scipy.ndimage import map_coordinates; from scipy.spatial import cKDTree
from matplotlib.path import Path; from pipeline.conforming_cut import split
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); cap=z["cap"].copy(); bg=z["brush_gold"].copy(); V0=V.copy()
tri=lambda q:np.cross(V[F[q,1]]-V[F[q,0]],V[F[q,2]]-V[F[q,0]]); BIN=np.array([7.8,-17.85,94.2])
BROW={"her right":((5.8,9.0,-16,-5,93.3,96.7)),"her left":((8.2,16.3,-26.3,-19.2,91.9,95))}
for nm,b in BROW.items():
    C=V[F].mean(1); m=(L==1)&(C[:,0]>b[0])&(C[:,0]<b[1])&(C[:,1]>b[2])&(C[:,1]<b[3])&(C[:,2]>b[4])&(C[:,2]<b[5]); q=np.flatnonzero(m); n=tri(q).sum(0); n/=np.linalg.norm(n); c=C[q].mean(0)
    u=np.cross([0,0,1],n); u/=np.linalg.norm(u); w=np.cross(n,u); R=np.array([u,w,n]); 
    if ((BIN-c)@u)>0: u=-u; R[0]=u                       # inner end = small u
    P=(V[np.unique(F[q])]-c)@R.T; lo,hi=P[:,0].min(),P[:,0].max(); e=np.linspace(lo,hi,41); k=np.digitize(P[:,0],e)-1; g=[i for i in range(40) if (k==i).sum()>8]; x=(e[:-1]+e[1:])[g]/2
    up=np.array([np.percentile(P[k==i,1],99) for i in g]); dn=np.array([np.percentile(P[k==i,1],1) for i in g]); t=(x-lo)/(hi-lo); s=(t>.08)&(t<.93)
    cen=np.polyfit(x[s],(up+dn)[s]/2,4); hw=np.polyfit(x[s],(up-dn)[s]/2,2); X=np.linspace(lo,hi,400); tt=(X-lo)/(hi-lo); H=np.maximum(np.polyval(hw,X),.3); HM=H.max()
    H=H*np.minimum(1,np.sqrt(np.clip(1-((.55-np.minimum(X-lo,.55))/.55)**2,0,1)))           # round inner end
    a=np.clip((tt-.45)/.55,0,1); H=H*(1-(1-.17/H[-1])*a**1.7)*np.sqrt(np.clip(1-((.5-np.minimum(hi-X,.5))/.5)**2,0,1))   # tail tapers, round tip
    Y=np.polyval(cen,X); g_=np.polyval(np.polyder(cen),X); NN=np.c_[-g_,np.ones_like(g_)]/np.hypot(1,g_)[:,None]; M_=np.c_[X,Y]; O=np.r_[M_+NN*H[:,None],(M_-NN*H[:,None])[::-1]]; path=Path(O); T=cKDTree(np.r_[O,(O+np.roll(O,-1,0))/2])
    sdf=lambda p:np.where(path.contains_points(p),1,-1)*T.query(p)[0]
    print(nm,"length %.2f, width max %.2f mm, frame normal"%(hi-lo,2*HM),n.round(2))
    # ---- smooth the clay
    Q=(V-c)@R.T; near=np.flatnonzero((Q[:,0]>lo-3.5)&(Q[:,0]<hi+3.5)&(np.abs(Q[:,1])<5)&(np.abs(Q[:,2])<4)); vn=np.zeros_like(V); fi=np.flatnonzero(np.isin(F,near).any(1)); fn=tri(fi)
    for j in range(3): np.add.at(vn,F[fi,j],fn)
    vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12); near=near[(vn[near]@n)>.15]; Qn=Q[near]; h=.05; gx=np.arange(lo-3,hi+3,h); gy=np.arange(-3.6,3.6,h); G=np.stack(np.meshgrid(gx,gy,indexing="ij"),-1)
    D=LinearNDInterpolator(Qn[:,:2],Qn[:,2])(G); sg=sdf(G.reshape(-1,2)).reshape(G.shape[:2]); below=G[...,1]<np.interp(G[...,0],X,Y)
    side=np.clip(-sg,0,None); W=np.where(below&(G[...,0]>lo-.1),np.clip((1.05-side)/.6,0,1),np.clip((2.3-side)/1.0,0,1)); W[~np.isfinite(D)]=0; W=W*W*(3-2*W); un=W>0; un[:3]=un[-3:]=False; un[:,:3]=un[:,-3:]=False; idx=-np.ones(un.shape,int); idx[un]=np.arange(un.sum())
    nx,ny=un.shape; d1=lambda n_:sp.diags([1.,-2.,1.],[-1,0,1],(n_,n_))/h**2; Lp=(sp.kron(d1(nx),sp.eye(ny))+sp.kron(sp.eye(nx),d1(ny))).tocsr(); Df=np.where(np.isfinite(D),D,0).ravel(); U=un.ravel(); need=np.asarray((abs(Lp)@U.astype(float))>0).ravel()
    B=Lp[need]; mu=(2*np.pi/3.2)**4; A=(B[:,U].T@B[:,U]+mu*sp.eye(U.sum())).tocsc(); Ds=Df.copy(); Ds[U]=spsolve(A,mu*Df[U]-B[:,U].T@(B[:,~U]@Df[~U]))
    near=np.flatnonzero((Q[:,0]>lo-2.9)&(Q[:,0]<hi+2.9)&(np.abs(Q[:,1])<3.5)&(np.abs(Q[:,2])<4)); Qn=Q[near]; ij=[(Qn[:,0]-gx[0])/h,(Qn[:,1]-gy[0])/h]; keep=np.abs(Qn[:,2]-map_coordinates(Df.reshape(un.shape),ij,order=1))<.3; near=near[keep]; Qn=Qn[keep]; ij=[a_[keep] for a_ in ij]; wv=map_coordinates(np.where(un,W,0),ij,order=1,cval=0); dv=map_coordinates(Ds.reshape(un.shape),ij,order=1); mv=np.where(wv>0,wv*(dv-Qn[:,2]),0); V[near]+=mv[:,None]*n
    print("  clay moved: vertices",(np.abs(mv)>1e-4).sum(),"p50/p99/max mm",np.percentile(np.abs(mv[wv>.5]),[50,99,100]).round(3))
    # ---- outline
    def relabel(sd,box,ink,other):
        global V,F,L,cap,bg
        Q=(V-c)@R.T; s=np.full(len(V),np.nan); i=np.flatnonzero((np.abs(Q[:,2])<3)&(np.abs(Q[:,1])<3.2)&(Q[:,0]>lo-1.5)&(Q[:,0]<hi+1.5)); s[i]=sd(Q[i,:2]); s[np.abs(s)>.4]=np.nan
        V,F,(L,cap,bg),*_=split(V,F,s,[L,cap,bg]); Cq=(V[F].mean(1)-c)@R.T; N_=tri(np.arange(len(F))); fr=(N_@n)>0; i=np.flatnonzero(fr&(np.abs(Cq[:,2])<3)&(np.abs(Cq[:,1])<3.2)&(Cq[:,0]>lo-1.5)&(Cq[:,0]<hi+1.5)); x=sd(Cq[i,:2])
        L[i[(x>0)&np.isin(L[i],other)]]=ink; k=i[(x<=0)&(x>-.9)&(L[i]==ink)]; k=k[((V[F[k]].mean(1)-c)@R.T)[:,1]>np.interp(((V[F[k]].mean(1)-c)@R.T)[:,0],X,Y-H)-.6]; L[k]=0
    relabel(sdf,None,1,[0])
# ---- bindi
C=V[F].mean(1); q=np.flatnonzero((L==7)&(np.linalg.norm(C-BIN,axis=1)<3)); c=C[q].mean(0); n=tri(q).sum(0); n/=np.linalg.norm(n); r=1.1
rad=lambda X:r-np.linalg.norm((X-c)-((X-c)@n)[:,None]*n,axis=1); i=np.flatnonzero(np.linalg.norm(V-c,axis=1)<2.2); s=np.full(len(V),np.nan); s[i]=rad(V[i]); s[np.abs(s)>.4]=np.nan; V,F,(L,cap,bg),*_=split(V,F,s,[L,cap,bg])
C=V[F].mean(1); i=np.flatnonzero((np.linalg.norm(C-c,axis=1)<2)&(L==0)); i=i[rad(C[i])>0]; L[i]=7; p=V[F[L==7]].reshape(-1,3); print("bindi size mm",np.ptp(p@np.cross([0,0,1],n)).round(2),np.ptp(p[:,2]).round(2))
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); k=np.unique(e[:,0]*(len(V)+1)+e[:,1],return_counts=True)[1]; print("edges not shared by 2:",(k!=2).sum(),"faces",len(F))
np.savez(sys.argv[2],v=V.astype(z["v"].dtype),f=F.astype(z["f"].dtype),l=L.astype(z["l"].dtype),cap=cap,brush_gold=bg)
