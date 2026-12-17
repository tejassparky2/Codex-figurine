"""k2_fix.py IN OUT : brow side walls (all 8), traced polygons on the clay (gridzoom coordinates), small islands."""
import sys, numpy as np, cv2; from common import *
from scipy import ndimage as ndi; from scipy.spatial import cKDTree; import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components
from qa_az import render as RD; from pipeline.conforming_cut import split
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); rgb=z["frgb"]; prot=z["protect"].copy(); brow=z["brow"].copy()
ar=lambda: np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
def nrm():
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
def adj(q):                                   # face pairs sharing an edge inside q
    f=F[q]; e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); t=np.tile(np.arange(len(q)),3); k=e[:,0]*(len(V)+1)+e[:,1]; o=np.argsort(k); k=k[o]; t=t[o]; m=k[1:]==k[:-1]; return t[:-1][m],t[1:][m]
# ---- brow side walls: grow from the traced brow over faces that are steep against the skin around it
A=ar(); N_=nrm(); C=V[F].mean(1)
for b in range(1,9):
    S=np.flatnonzero(brow==b); c=C[S].mean(0); q=np.flatnonzero(np.linalg.norm(C-c,axis=1)<9); d=cKDTree(C[S]).query(C[q])[0]; ink=brow[q]==b
    far=(d>1.2)&(d<2.6)&(L[q]==0); T=cKDTree(C[q[far]]); _,k=T.query(C[q],k=60); base=(N_[q[far]][k]*A[q[far]][k][...,None]).sum(1); base/=np.linalg.norm(base,axis=1,keepdims=True)
    steep=(N_[q]*base).sum(1)<np.cos(np.radians(24)); ok=ink|(steep&(d<(1.1 if b in (3,4) else .45))&np.isin(L[q],[0,1,9,3])&~prot[q]); x,y=adj(q); on=ink.copy()
    for _ in range(60):
        n=on.copy(); n[x]|=on[y]&ok[x]; n[y]|=on[x]&ok[y]
        if (n==on).all(): break
        on=n
    add=q[on&(L[q]!=1)]; off=q[~on&(d<1.3)&(L[q]==1)&~prot[q]]; x2=N_[off]; L[add]=1; hairish=np.zeros(len(off),bool)
    # black left round the brow that is not hair (own small components) -> skin
    bl=np.flatnonzero((L==1)&(np.linalg.norm(C-c,axis=1)<14)&~((brow==b)|np.isin(np.arange(len(F)),q[on]))); u,v=adj(bl); n_,cc=connected_components(sp.coo_matrix((np.ones(len(u)),(u,v)),(len(bl),)*2),False); ca=np.bincount(cc,A[bl]); near=np.isin(bl,off); sm=bl[(ca[cc]<8)&np.isin(cc,np.unique(cc[near]))&(cKDTree(C[S]).query(C[bl])[0]<1.5)&~prot[bl]]; L[sm]=0
    brow[q[on]]=b; print("brow",b,"wall added",round(A[add].sum(),2),"left-over black -> skin",round(A[sm].sum(),2))
# ---- traced polygons
def poly(nm,x,q,yaw,P,frm,to,dep=.6,keep=True,el=0,ppm=40):
    global V,F,L,rgb,prot,brow
    P=np.array(P,float)-[x,q]; hw=np.abs(P).max()+1; c=np.array(HD[nm],float)+[x,0,q]; ids,fr=RD.ortho(RD.EmbreeIds(V,F),None,RD.view_dir(yaw,el),c,hw,hw,ppm); ok=ids>=0; i0=np.clip(ids,0,None)
    d=np.where(ok,(V[F[i0]].mean(2)-c)@fr["d"],99); d=ndi.maximum_filter(ndi.median_filter(d,5),5); m=np.zeros(ids.shape,"u1"); cv2.fillPoly(m,[np.c_[(P[:,0]+hw)*ppm,(hw-P[:,1])*ppm].round().astype(np.int32)],1); m=m>0
    s=ndi.gaussian_filter((ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m))/ppm,.05*ppm)
    def fld(X):
        xy=RD.project(fr,X); v=ndi.map_coordinates(s,[xy[:,1],xy[:,0]],order=1,cval=-9); v[(X-c)@fr["d"]>ndi.map_coordinates(d,[xy[:,1],xy[:,0]],order=0,cval=-99)+dep]=-9; return v
    sv=np.full(len(V),np.nan); m=np.linalg.norm((V-c)-((V-c)@fr["d"])[:,None]*fr["d"],axis=1)<hw*1.5; t=fld(V[m]); t[np.abs(t)>.4]=np.nan; sv[m]=t
    V,F,(L,rgb,prot,brow),*_=split(V,F,sv,[L,rgb,prot,brow]); C=V[F].mean(1); i=np.flatnonzero(np.linalg.norm((C-c)-((C-c)@fr["d"])[:,None]*fr["d"],axis=1)<hw*1.5); t=fld(C[i]); w=i[(t>0)&np.isin(L[i],frm)]; print(nm,frm,"->",to,"mm2",round(ar()[w].sum(),2)); L[w]=to
    if keep: prot[i[(t>0)&(t<.3)]]=True
poly("boy",6,7,-20,[(3.3,7.9),(3.75,7.2),(4.3,6.35),(4.85,5.65),(5.25,5.05),(5.28,4.65),(4.9,4.42),(4.2,4.55),(3.0,5.2),(2.6,7)],[0],1)
poly("boy",-3,8,0,[(.25,8.75),(.6,8.2),(1.1,7.5),(1.45,6.9),(1.5,6.5),(1.2,6.22),(.6,6.3),(-.6,6.9),(-.4,8.6)],[0],1)
poly("boy",-8,3,75,[(-13.6,1.82),(-9.5,2.36),(-9.5,4),(-13.6,4)],[6],1); poly("boy",-8,3,75,[(-9.5,2.36),(-6,2.68),(-6,4),(-8.2,3.2)],[6],0)
poly("boy",-8,3,75,[(-13.0,.7),(-9.6,1.02),(-9.6,0),(-13.0,-.2)],[6],1); poly("boy",-8,3,75,[(-9.6,1.02),(-4.4,1.45),(-4.4,.4),(-9.6,0)],[6],0)
poly("boy",1,-1,-10,[(-.25,-1.12),(.3,-.98),(1.1,-1.04),(1.5,-1.35),(1.62,-2),(1.6,-3),(1.82,-4),(2.0,-4.7),(-2.5,-4.7),(-1.5,-3.5),(-.85,-2.55),(-.5,-1.65)],[6],0)
poly("mom",-1,11,0,[(-4.8,14.95),(-3,15.05),(0,15.0),(2,14.9),(4.3,14.72),(4.3,15.8),(-4.8,15.8)],[0],1); poly("mom",-1,11,0,[(-4.4,14.93),(-3,15.03),(0,14.98),(2,14.88),(4.0,14.72),(4.0,14.2),(-4.2,14.2)],[1],0)
poly("boy",6,5,-20,[(3.5,4.85),(4.2,4.52),(4.8,4.40),(5.25,4.55),(5.45,5.0),(5.9,4.9),(5.9,3.45),(5.2,3.65),(4.6,3.77),(4,3.78),(3.4,3.62)],[1],0)
poly("boy",-9,2,30,[(-10.35,2.34),(-9.4,1.95),(-9.4,2.7),(-10.3,2.7)],[6],0,el=35)
poly("boy",6.5,-3,0,[(4.0,-4.2),(4.2,-4.65),(4.6,-5.0),(5.2,-5.25),(5.4,-4.4),(4.3,-3.7)],[0],1,dep=.1)
poly("girl",5,5,0,[(3.4,6.95),(4,6.35),(4.5,5.75),(5,5.25),(5.5,4.8),(6.0,4.4),(6.6,3.9),(7.5,5),(5.5,7.5)],[0],1,dep=2.5)
poly("girl",-8,-4,30,[(-8.25,.3),(-8.05,-1.5),(-7.75,-3),(-7.3,-4.5),(-7.0,-5.5),(-6.7,-6.5),(-6.2,-7.25),(-7,-7.2),(-8,-6.3),(-8.6,-4.5),(-9,0)],[0],1)
# ---- body: fingertips, strap edges, small leaks
poly("boy",-11,-18,-45,[(-10.05,-16.2),(-9.2,-17.3),(-8.75,-18.2),(-8.85,-18.85),(-9.3,-19.2),(-10.05,-19.25),(-9.5,-20.3),(-9.48,-21),(-9.9,-21.6),(-10.5,-21.77),(-11.3,-21.6),(-11.1,-22.4),(-11.1,-23.4),(-14,-23.4),(-14,-16)],[4],0)
poly("boy",-11,-18,-45,[(-10.05,-16.15),(-9.9,-15.75),(-9.0,-15.3),(-8.5,-15.8),(-7.9,-15.9),(-8.4,-17.6),(-8.7,-18.1),(-9.15,-17.22),(-9.7,-16.65)],[0],4,dep=.4)
poly("boy",-8,-50,0,[(-7.2,-45.95),(-6.7,-47.5),(-6.45,-49),(-6.3,-50),(-6.15,-50.4),(-6.3,-51),(-6.7,-51.3),(-7.3,-51.2),(-7.65,-51),(-7.75,-52.5),(-7.95,-53.3),(-8.2,-53.7),(-9,-53.78),(-10,-53.2),(-10,-46)],[2],0)
poly("boy",-5,-50,-60,[(-5.2,-46.05),(-4.35,-46.15),(-4.1,-47.5),(-4.05,-49.5),(-4.12,-50.8),(-4.6,-51.32),(-5.3,-51.4),(-5.22,-52.5),(-5.35,-53.6),(-5.7,-53.82),(-6.1,-53.95),(-7,-53.5),(-7,-46)],[2],0)
poly("mom",6,-32,200,[(8.7,-28.2),(6,-33.35),(4,-36.8),(1.8,-40.4),(0,-40.4),(6,-28)],[7],1)
poly("mom",6,-46,215,[(6.5,-39.5),(4.4,-42.3),(2.8,-44.7),(2.2,-46),(2.3,-47),(2.65,-48.2),(.5,-48.5),(.5,-43),(4,-40)],[7],1); poly("mom",6,-46,215,[(5.2,-46.75),(4,-47.45),(2.6,-48.1),(2.6,-49),(6,-48)],[7],1)
poly("mom",6,-46,215,[(6.7,-39.7),(4.6,-42.4),(3,-44.7),(2.45,-46),(2.6,-47),(2.9,-47.75),(4,-47.2),(4.9,-46.6),(5.8,-45.5),(6.9,-43.9),(9.3,-40.4)],[1],7)
poly("mom",0,-37,235,[(7,-33.95),(4.5,-37),(2,-39.9),(-.2,-42.8),(-.6,-44),(1,-44),(3.5,-41),(7,-36.6)],[1],7); poly("mom",0,-37,235,[(7,-33.8),(4.4,-36.95),(1.9,-39.85),(-.3,-42.8),(-1.5,-42.8),(0,-39),(5.5,-33.5)],[7],1)
poly("boy",10,-2,-30,[(12.9,-1.1),(13.05,-2.33),(14.1,-2.74),(14.1,-1.1)],[6],1)
poly("boy",-11,-2,0,[(-9.9,2.2),(-9.72,1.42),(-9.4,1.12),(-9.3,2.2)],[6],0,el=35); poly("boy",-11,-2,0,[(-8.8,-.8),(-8.4,-.82),(-8.18,-1.15),(-8.35,-1.3),(-8.8,-1.2)],[0],6,el=35)
poly("mom",-7,-24,30,[(-11.9,-18.4),(-12.05,-20.2),(-11.67,-21.5),(-11.17,-23),(-10.17,-25.6),(-9.17,-28.2),(-8.2,-30.7),(-7.5,-32.6),(-9,-33),(-12.8,-22),(-12.8,-18.4)],[7],1)
poly("mom",-5,-22,-20,[(-3.8,-22.1),(-2,-22.0),(-2.3,-22.7),(-3.1,-23.8),(-3.9,-23.7)],[0],3,dep=1.)
poly("boy",-13,2,20,[(-15.1,4.3),(-14.2,4.15),(-13.95,3.75),(-13.6,3.3),(-13.4,3.08),(-13.1,2.85),(-13.05,2.4),(-14,2.4),(-14.4,3.2),(-15.1,3.7)],[1,6],0,el=30)
poly("mom",-9,-24,0,[(-8.75,-22.5),(-8.6,-22.85),(-9.1,-23.6),(-9.75,-24.2),(-10.4,-24.45),(-10.7,-23.5),(-9.5,-22.4)],[0],3,dep=1.5)
poly("mom",4,-33,70,[(-3.2,-31.7),(-2.55,-32.8),(-2.3,-33.5),(-3.5,-34),(-4.5,-33),(-4,-31)],[7],1)
A=ar(); C=V[F].mean(1); u,v=adj(np.arange(len(F))); same=L[u]==L[v]; n_,cc=connected_components(sp.coo_matrix((np.ones(same.sum()),(u[same],v[same])),(len(F),)*2),False); ca=np.bincount(cc,A)
for l,to,p in ((0,2,(19,-10.6,.8)),(1,8,(35.8,-6.8,30.2)),(0,2,(-32.8,-4.7,45.7)),(6,0,(-27.4,.6,84.7)),(3,0,(-38.5,.5,79.7)),(3,0,(5.9,6,89.4)),(7,0,(7.8,4.1,89.2)),(7,1,(27.8,.6,74.7)),(1,0,(4.4,-3,110.6))):
    q=np.flatnonzero((L==l)&(ca[cc]<16)&(np.linalg.norm(C-p,axis=1)<4)); m=np.isin(cc,np.unique(cc[q])) if len(q) else np.zeros(len(F),bool); print("patch",l,"->",to,round(A[m].sum(),2)); L[m]=to
# ---- small islands on the heads -> the colour around them (catchlights, teeth, protected shapes stay)
A=ar(); C=V[F].mean(1); u,v=adj(np.arange(len(F))); same=L[u]==L[v]; n_,cc=connected_components(sp.coo_matrix((np.ones(same.sum()),(u[same],v[same])),(len(F),)*2),False); ca=np.bincount(cc,A); tot=0
big=ca[cc]<3.; a,b=u[~same],v[~same]; nbr={}
for p,r in ((a,b),(b,a)):
    for i_ in np.flatnonzero(big[p]): nbr.setdefault(cc[p[i_]],[]).append(L[r[i_]])
head=np.zeros(len(F),bool)
for h in HD.values(): head|=(np.abs(C-np.array(h))<[14,14,15]).all(1)
fi=np.unique(cc,return_index=True)[1]
for k,w in nbr.items():
    l=L[fi[k]]; w=np.array(w); m=np.bincount(w).argmax()
    if head[fi[k]] and l in (0,1) and m in (0,1) and (w==m).mean()>.9 and ca[k]<(2.5 if l==0 else .6): f_=cc==k; L[f_]=m; tot+=ca[k]
print("small islands mm2",round(tot,2)); np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=L,frgb=rgb,protect=prot,parent=np.arange(len(F)))
