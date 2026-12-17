"""mom: both brows rebuilt from ONE mirrored outline in her head frame (owner "mother eyebrows should be uniform and same on both eyes"): old brow clay flattened to skin, the same smooth pad raised on both sides"""
from lash import *
UP=[(2.4,6.9),(2.65,7.4),(3.1,7.72),(3.8,7.9),(4.8,7.92),(5.6,7.83),(6.4,7.65),(7.2,7.38),(8,7.0),(8.8,6.48),(9.5,5.85),(10.0,5.22),(10.35,4.6),(10.55,4.1),(10.56,3.82),(10.38,3.74)]
LO=[(10.0,3.93),(9.6,4.2),(8.8,4.73),(8,5.13),(7.2,5.42),(6.4,5.58),(5.6,5.64),(4.8,5.63),(4,5.58),(3.2,5.56),(2.75,5.7),(2.45,6.1),(2.36,6.5)]
H,RR=float(sys.argv[1]) if len(sys.argv)>1 else .5,.8
M=Mesh("eyes/mom_b.npz"); r=np.radians(-4.6); c0=np.array([-.45,-5.3]); Ro=np.array([[np.cos(r),-np.sin(r)],[np.sin(r),np.cos(r)]]); O=spl(UP+LO,True,900)
def dil(m,k,p): return cv2.dilate(m.astype("u1"),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(k*p)+1,)*2))>0
for nm,s,D in (("L",-1,(-2.4,4.2)),("R",1,(-2.6,3.2))):
    W=View(M,(15.2,-16,117.5,8),12.,50); P=c0+(O*[s,1])@Ro.T; sd=ndi.gaussian_filter(W.sd(P),1.5); lab=np.where(W.ids>=0,M.L[np.clip(W.ids,0,None)],-1); dok=(W.d>D[0])&(W.d<D[1])
    old=dil(sd>0,.6,W.ppm)&(lab==1)&dok; reg=dil(old|((sd>0)&dok),.3,W.ppm)&np.isin(lab,(0,1))&dok; rs=ndi.gaussian_filter((ndi.distance_transform_edt(reg)-ndi.distance_transform_edt(~reg))/W.ppm,2)
    cutat(M,W,rs,D)
    i,t=facs(M,W,rs,D); C=M.C[i]; rel=W.dep(C)-W.at(W.d,C); w=i[(t>0)&(np.abs(rel)<.95)&np.isin(M.L[i],(0,1))]
    a,b=adj(M.V,M.F); q=np.zeros(len(M.F),bool); q[w]=True; k=q[a]&q[b]; n,c=cc(coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(len(M.F),)*2),directed=False); w=w[c[w]==np.bincount(c[w],M.A[w]).argmax()]
    # the patch as its own small mesh (rim vertices never move, so it goes back exactly)
    S=Mesh.__new__(Mesh); u,f=np.unique(M.F[w],return_inverse=True); S.V=M.V[u].copy(); S.F=f.reshape(-1,3); S.L=np.zeros(len(w),np.int16); S.cap=M.cap[w].copy(); S.p=M.p[w].copy(); S.t=np.zeros(len(w),bool)
    N=len(S.V); E3=np.sort(np.r_[S.F[:,[0,1]],S.F[:,[1,2]],S.F[:,[2,0]]],1); e,cnt=np.unique(E3,axis=0,return_counts=True); rim=np.zeros(N,bool); rim[e[cnt==1]]=True; vi=np.flatnonzero(~rim); o=np.flatnonzero(rim)
    def lap(F,N): e=np.unique(np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1),axis=0); return coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(N,N)).tocsr()
    G=lap(S.F,N); dg=np.asarray(G.sum(1)).ravel(); L_=(diags(dg)-G).tocsr(); V0=S.V.copy(); S.V[vi]=np.c_[[spsolve(L_[vi][:,vi].tocsc(),-(L_[vi][:,o]@V0[o])[:,k]) for k in range(3)]].T
    hd=cKDTree(M.V[np.unique(M.F[~np.isin(np.arange(len(M.F)),w)&(M.L==1)])]).query(S.V)[0]; r1=rim|((np.asarray(G@rim.astype(float)).ravel()>0)&(W.at(rs,V0)<.2)&(hd>.3)); S.V[r1]=V0[r1]; fr=np.flatnonzero(~r1); B=(diags(1/dg)@L_)[vi]; Bf=B[:,fr]; Q=(Bf.T@Bf).tocsc(); fx=np.flatnonzero(r1); Vh=S.V.copy()     # least bending: meets the skin around it smoothly, no dip
    S.V[fr]=np.c_[[spsolve(Q,-(Bf.T@(B[:,fx]@S.V[fx,k]))) for k in range(3)]].T; print(nm,"smooth vs taut skin max mm",np.linalg.norm(S.V-Vh,axis=1).max().round(2)); print(nm,"old height mm",np.percentile(np.linalg.norm(S.V-V0,axis=1)[vi],[50,95]).round(2),"patch verts",N)
    rimk={tuple(v) for v in M.V[u[rim]]}; n_=W.ids.shape[0]; X,Z=np.meshgrid(np.arange(n_)/W.ppm-W.hw,W.hw-np.arange(n_)/W.ppm)
    def cut(im,band=.5,lim=-.1): h=W.at(im,S.V); h[(np.abs(h)>band)|(W.at(sd,S.V)<lim)|np.array([tuple(v) in rimk for v in S.V])]=np.nan; S.cut(h)
    cut(sd,.4,-9)
    for g in np.arange(-11.97,12,.16): cut(X-g); cut(Z-g)
    for lv in (.06,.16,.32,.55): cut(sd-lv,.3)
    x=W.at(sd,S.V); fn=np.cross(S.V[S.F[:,1]]-S.V[S.F[:,0]],S.V[S.F[:,2]]-S.V[S.F[:,0]]); C=S.C; nb=cKDTree(C); nn=np.array([fn[j].sum(0) for j in nb.query_ball_point(S.V,.9)]); nn/=np.linalg.norm(nn,axis=1,keepdims=True)
    h=np.where(x>1e-3,H*np.sqrt(1-(1-np.clip(x/RR,0,1))**2),0); S.L[:]=np.where(W.at(sd,C)>0,1,0); isr=np.array([tuple(v) in rimk for v in S.V]); h[isr]=0; S.V=S.V+nn*h[:,None]
    keep=np.ones(len(M.F),bool); keep[w]=False; mp={tuple(M.V[j]):j for j in u[rim]}; ix=np.empty(len(S.V),np.int64); new=[]
    for j,v in enumerate(S.V):
        g=mp.get(tuple(v)) if isr[j] else None
        if g is None: ix[j]=len(M.V)+len(new); new.append(v)
        else: ix[j]=g
    M.V=np.r_[M.V,np.array(new)]; M.F=np.r_[M.F[keep],ix[S.F]]; M.L=np.r_[M.L[keep],S.L]; M.cap=np.r_[M.cap[keep],S.cap]; M.p=np.r_[M.p[keep],S.p]; M.t=np.r_[M.t[keep],S.t]
    us=np.zeros(len(M.V),bool); us[M.F]=True; M.F=(np.cumsum(us)-1)[M.F]; M.V=M.V[us]; print(nm,"pad mm2",S.A[S.L==1].sum().round(2),"faces",len(S.F),"rim",rim.sum())
    tv=W.at(rs,M.V); dv=W.dep(M.V); sv=W.at(sd,M.V); bl=np.zeros(len(M.V),bool); bl[M.F[M.L!=0]]=True; k=np.flatnonzero((np.abs(tv)<.7)&(sv<-.02)&(dv>D[0])&(dv<D[1])&~bl&(np.linalg.norm(M.V-W.c,axis=1)<18)); G=lap(M.F,len(M.V))[k]; dg=np.asarray(G.sum(1)).ravel()[:,None]; lam=.6*np.clip((.7-np.abs(tv[k]))/.25,0,1)[:,None]; V1=M.V.copy()
    for _ in range(40): M.V[k]+=lam*(G@M.V/dg-M.V[k])
    print(nm,"iron round the pad, max mm",np.linalg.norm(M.V-V1,axis=1).max().round(2))
M.specks(.1,zone=lambda C:(C[:,1]<-6)&(C[:,2]>111)&(C[:,2]<124)); M.save("eyes/mom_c.npz")
