"""belt buckles grey (silver in the art; texture shape on the front camera), dad's ankle specks black, brown crumbs.  h1_details.py IN OUT"""
import sys, numpy as np, cv2
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R,R+"/scripts"]
from qa_az import render as RD
from pipeline.conforming_cut import split
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16); rgb=z["frgb"]; prot=z["protect"]; par=np.arange(len(F)); ppm=40
E=RD.EmbreeIds(V,F)
A=lambda: np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
C=V[F].mean(1); m=(C[:,2]<14)&(L==0); print("skin at the shoes -> black",A()[m].sum().round(2)); L[m]=1
m=np.flatnonzero(L==4); f=F[m]; n,cc=connected_components(coo_matrix((np.ones(len(m)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),shape=(len(V),)*2),directed=False); ar=np.bincount(cc[f[:,0]],A()[m],minlength=n); s=ar[cc[f[:,0]]]<20; print("brown crumbs -> black",A()[m][s].sum().round(2)); L[m[s]]=1
# glasses rim pressed on the nose: an elliptic tube round the rim's centre line (read off the clay, work/rim.jpg)
from scipy.spatial import cKDTree
cp=np.array([(-23.0,127.9,-17.5),(-23,127,-17.4),(-22.95,126,-17.2),(-22.5,125,-17.0),(-21.95,124.2,-16.7),(-21,123.85,-16.1),(-20,123.55,-15.6),(-18.65,123.45,-15.0),(-17.4,123.48,-14.6)]); tt=np.linspace(0,len(cp)-1,400); cv=np.c_[[np.interp(tt,np.arange(len(cp)),cp[:,i]) for i in range(3)]].T; o_=np.c_[cv[:,0],np.full(len(cv),-200.),cv[:,1]]; pr,ds=E.cast(o_,np.repeat([[0,1.,0]],len(cv),0)); yy=-200+ds; cv[:,2]=ndi.gaussian_filter1d(ndi.median_filter(yy,41,mode='nearest'),12,mode='nearest')+.6; print('rim front y',cv[::50,2].round(1))
bx=(C[:,0]>-24.2)&(C[:,0]<-17.6)&(C[:,2]>122.4)&(C[:,2]<128.2)&(C[:,1]<-12)&~((C[:,2]>126.3)&(C[:,0]>-22.45)); ii=np.flatnonzero(bx); sc=np.array([1/.55,1/.55,1/.85]); d,_=cKDTree(cv*sc).query(C[ii][:,[0,2,1]]*sc); old=L[ii].copy(); L[ii]=np.where(d<1,1,np.where((old==1)&(d>=1),0,old)); print("rim on the nose: faces changed",int((L[ii]!=old).sum())); prot[ii]=False
# grey only on dad's hair / brows and the right man's trousers and loops
lab=cv2.cvtColor(rgb[None].astype(np.float32)/255,cv2.COLOR_RGB2LAB)[0]; g=(L==3)&(C[:,2]<100)&((C[:,0]<12)|(C[:,2]>77)); print("grey crumbs mm2",A()[g].sum().round(2)); D=np.stack([np.linalg.norm(lab[g]-np.array(q,float),axis=1) for q in ((64,33,56),(4,0,2),(94,1,6))],1); L[g]=D.argmin(1)
g=(L==3)&(C[:,0]>12)&(C[:,2]>66)&(C[:,2]<77)&(lab[:,0]<13); print("belt grey -> black",A()[g].sum().round(2)); L[g]=1
# brow tails turn away from the front camera: paint them from a camera turned 40 deg, same texture rule
kk=lambda r,q: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(r*q)+1,)*2)
for nm,c0,eyes,bl in (("left",(-24.8,-17,128.7),((-4.85,.9),(4.6,-.7)),1),("dad",(1.8,-20,123.2),((-5.3,.96),(4.9,-.75)),3),("right",(28.7,-18,127.5),((-4.7,-.4),(4.9,.87)),1)):
    for sd,(ex,ez) in zip((-1,1),eyes):
        c0=np.array(c0,float); E=RD.EmbreeIds(V,F); C=V[F].mean(1); lab=cv2.cvtColor(rgb[None].astype(np.float32)/255,cv2.COLOR_RGB2LAB)[0]
        cen=c0+np.array([sd*7.0,3,ez+3]); q=50; hw=6.5; ids,fr=RD.ortho(E,None,RD.view_dir(-sd*40,0),cen,hw,hw,q); n_=ids.shape[0]; P=C[np.clip(ids,0,None)]-c0; lb=lab[np.clip(ids,0,None)]
        zt=P[...,2]; xt=P[...,0]; ok=(ids>=0)&(xt*sd>1.5)&(xt*sd<12.5)&(zt-ez>.6)&(zt-ez<7.2)
        if nm=="left": ok&=np.where(xt>0,zt>2.5-.13*(xt-2.4),zt>4.5)&(P[...,1]>-.5-.0*xt)|((L[np.clip(ids,0,None)]==1)&ok&(zt>np.where(xt>0,3.0,4.7)))
        g=ok&((lb[...,0]<42) if bl==1 else (np.hypot(lb[...,1],lb[...,2])<52)); g=cv2.morphologyEx(g.astype("u1"),cv2.MORPH_CLOSE,kk(.2,q)); g=cv2.morphologyEx(g,cv2.MORPH_OPEN,kk(.22,q)); l_,k_=ndi.label(g)
        if not k_: print(nm,sd,"no brow"); continue
        mid=[ndi.mean(np.abs(xt*sd-6.5),l_,i+1)+ (0 if (l_==i+1).sum()/q**2>3 else 99) for i in range(k_)]; g=ndi.binary_fill_holes(l_==int(np.argmin(mid))+1)
        s_=ndi.gaussian_filter(np.clip((ndi.distance_transform_edt(g)-ndi.distance_transform_edt(~g))/q,-1.5,1.5),.16*q)
        yd=np.where(ids>=0,(C[np.clip(ids,0,None)]-cen)@fr["d"],99); yd=ndi.minimum_filter(yd,15)
        def fb(P_,dep=2.0):
            xy=RD.project(fr,P_); v_=ndi.map_coordinates(s_,[xy[:,1],xy[:,0]],order=1,cval=np.nan); d_=(P_-cen)@fr["d"]-ndi.map_coordinates(yd,[xy[:,1],xy[:,0]],order=0,cval=99); v_[(d_>dep)|((P_[:,0]-c0[0])*sd<4.0)|((P_[:,0]-c0[0])*sd>12.5)|(P_[:,1]>c0[1]+14)]=np.nan; return v_
        sv=np.full(len(V),np.nan); m=np.abs(V-cen).max(1)<9; sv[m]=fb(V[m]); sv[np.abs(sv)>.5]=np.nan; V,F,(L,rgb,prot,par),k1,*_=split(V,F,sv,[L,rgb,prot,par]); C=V[F].mean(1); i=np.flatnonzero(np.abs(C-cen).max(1)<9); t=np.nan_to_num(fb(C[i]),nan=-9); tail=(C[i,0]-c0[0])*sd>5.6
        K=np.load(sys.argv[1].replace("f3","f2_shapes"))[nm+"_K"]; rk=ndi.map_coordinates(K,[(13-(C[i,2]-c0[2]))*50-.5,(C[i,0]-c0[0]+13)*50-.5],order=0,cval=0)>.5; gy=(C[i,1]-c0[1])
        er=tail&(t<=0)&(t>-1.2)&(L[i]==bl)&~(rk if nm=="left" else np.zeros(len(i),bool)); L[i[er]]=0; L[i[tail&(t>0)&(L[i]==0)]]=bl; print(nm,sd,"brow tail mm2",round((s_>0).sum()/q**2,1))
E=RD.EmbreeIds(V,F); C=V[F].mean(1)
for nm,c,hw,hh in (("left",(-27.3,-12,71.4),3.6,3.0),("right",(28.3,-12,71.2),3.4,3.0)):
    E=RD.EmbreeIds(V,F); ids,fr=RD.ortho(E,None,RD.view_dir(0,0),np.array(c,float),hw,hh,ppm); col=rgb[np.clip(ids,0,None)].astype("u1"); lab=cv2.cvtColor(col.astype(np.float32)/255,cv2.COLOR_RGB2LAB); lp=L[np.clip(ids,0,None)]
    g=(lab[...,0]>33)&(lab[...,0]<88)&(np.hypot(lab[...,1],lab[...,2])<22)&(lp==1); k=lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(r*ppm)+1,)*2)
    g=cv2.morphologyEx(g.astype("u1"),cv2.MORPH_CLOSE,k(.2)); g=cv2.morphologyEx(g,cv2.MORPH_OPEN,k(.1)); lb,q=ndi.label(g); sz=np.bincount(lb.ravel())/ppm**2; sz[0]=0; g=sz[lb]>.6; g=cv2.dilate(g.astype("u1"),k(.07))>0
    s=(ndi.distance_transform_edt(g)-ndi.distance_transform_edt(~g))/ppm; s=ndi.gaussian_filter(np.clip(s,-.6,.6),.07*ppm); print(nm,"buckle mm2",round((s>0).sum()/ppm**2,2))
    cv2.imwrite(sys.argv[2]+f"_{nm}.png",np.hstack([col,np.where((s>0)[...,None],np.array([140,151,157]),np.array([20,20,22])).astype("u1")])[...,::-1])
    def fld(P):
        x=(P[:,0]-c[0]+hw)*ppm-.5; y=(hh-P[:,2]+c[2])*ppm-.5; v=ndi.map_coordinates(s,[y,x],order=1,cval=np.nan); v[P[:,1]>(-2 if nm=='left' else 4)]=np.nan; return v
    sv=fld(V); V,F,(L,rgb,prot,par),n_,*_=split(V,F,sv,[L,rgb,prot,par]); C=V[F].mean(1); L[(np.nan_to_num(fld(C),nan=-9)>0)&(L==1)]=3
for lb_,to,mn in ((1,0,.5),(0,1,.3)):                        # crumbs on the heads
    m=np.flatnonzero((L==lb_)&(C[:,2]>105)); f=F[m]; n,cc=connected_components(coo_matrix((np.ones(len(m)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),shape=(len(V),)*2),directed=False); ar=np.bincount(cc[f[:,0]],A()[m],minlength=n); s_=ar[cc[f[:,0]]]<mn; print("head crumbs",lb_,"->",to,A()[m][s_].sum().round(2)); L[m[s_]]=to
np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=L,frgb=rgb,protect=prot,parent=par)
