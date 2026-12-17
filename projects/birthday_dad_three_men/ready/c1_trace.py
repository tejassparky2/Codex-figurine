"""owner 2026-12-17 (circles): uncoloured hair tip, brow rims and tails, skin patch + ragged black on the glasses.  c1_trace.py g5.npz p2.npz OUT
Method of family_four_heart k1/k2: outlines traced on the clay (gridzoom, mm from the head centre), conforming cut, brow side walls grown where steep."""
import sys, numpy as np, cv2; from common import *
from scipy import ndimage as ndi; from scipy.spatial import cKDTree; import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components
from qa_az import render as RD; from pipeline.conforming_cut import split; import edge_cut as EC
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); brow=np.zeros(len(F),np.int8); touch=np.zeros(len(F),bool)
ar=lambda: np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
def nrm(V,F):
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
def adj(q):
    f=F[q]; e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); t=np.tile(np.arange(len(q)),3); k=e[:,0]*(len(V)+1)+e[:,1]; o=np.argsort(k); k=k[o]; t=t[o]; m=k[1:]==k[:-1]; return t[:-1][m],t[1:][m]
def cut(sv):
    global V,F,L,brow,touch,new
    V,F,(L,brow,touch,new),*_=split(V,F,sv,[L,brow,touch,new])
# ---- glasses: which faces are our additions (not on the original surface)
o=np.load(sys.argv[2]); Vo=o["v"].astype(float); Fo=o["f"].astype(np.int64); Co=Vo[Fo].mean(1); bx=lambda C:(C[:,0]>-42)&(C[:,0]<-10.5)&(C[:,1]<0)&(C[:,2]>119)&(C[:,2]<136.5); i=np.flatnonzero(bx(Co)); No=nrm(Vo,Fo[i])
C=V[F].mean(1); q=np.flatnonzero(bx(C)); d,k=cKDTree(Co[i]).query(C[q],k=6); pl=np.abs(((C[q][:,None]-Co[i][k])*No[k]).sum(-1)); on=((pl<.012)&(d<.2)).any(1); new=np.zeros(len(F),bool); new[q[~on]]=True; print("added glasses faces",new.sum(),"mm2",ar()[new].sum().round(1))
fr=(L==1)&bx(C); pf=lambda X:-15.6-.21*(-14.5-X[:,0])-.13*(X[:,2]-127); m=fr&(np.abs(C[:,1]-pf(C))<.5)&(nrm(V,F)[:,1]<-.7); G=np.linalg.lstsq(np.c_[C[m][:,[0,2]],np.ones(m.sum())],C[m,1],rcond=None)[0]; dep=lambda X:X[:,1]-(X[:,[0,2]]@G[:2]+G[2]); print("frame plane",G.round(3),"rms",np.std(dep(C[m])).round(2))
lint=lambda X:(((X[:,0]>-34.2)&(X[:,0]<-26.3)&(X[:,2]>130.6))|((X[:,0]>-23)&(X[:,0]<-15.2)&(X[:,2]>128.6)))
L[new]=1; sv=np.full(len(V),np.nan); w=np.unique(F[new]); w=w[lint(V[w])]; t=dep(V[w])-2.0; t[np.abs(t)>.5]=np.nan; sv[w]=t; cut(sv)
C=V[F].mean(1); n=nrm(V,F); sk=new&lint(C)&(dep(C)>2.0)&(n[:,2]>.3); L[sk]=0; touch|=new; print("lintel top skin mm2",ar()[sk].sum().round(2))
# ---- traced polygons
def poly(nm,x,q,yaw,P,frm,to,dep_=.6,b=0,ppm=45,nw=False,el=0,y=0,only=0):
    P=np.array(P,float)-[x,q]; hw=np.abs(P).max()+1; c=np.array(HD[nm],float)+[x,y,q]; ids,f_=RD.ortho(RD.EmbreeIds(V,F),None,RD.view_dir(yaw,el),c,hw,hw,ppm); ok=ids>=0; i0=np.clip(ids,0,None)
    d=np.where(ok,(V[F[i0]].mean(2)-c)@f_["d"],99); d=ndi.maximum_filter(ndi.median_filter(d,5),5); m=np.zeros(ids.shape,"u1"); cv2.fillPoly(m,[np.c_[(P[:,0]+hw)*ppm,(hw-P[:,1])*ppm].round().astype(np.int32)],1); m=m>0
    s=ndi.gaussian_filter((ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m))/ppm,.08*ppm)
    def fld(X):
        xy=RD.project(f_,X); v=ndi.map_coordinates(s,[xy[:,1],xy[:,0]],order=1,cval=-9); v[(X-c)@f_["d"]>ndi.map_coordinates(d,[xy[:,1],xy[:,0]],order=0,cval=-99)+dep_]=-9; return v
    near=lambda X:(np.linalg.norm((X-c)-((X-c)@f_["d"])[:,None]*f_["d"],axis=1)<hw*1.5)
    sv=np.full(len(V),np.nan); m=near(V); t=fld(V[m]); t[np.abs(t)>.4]=np.nan; sv[m]=t; cut(sv); C=V[F].mean(1); i=np.flatnonzero(near(C)); t=fld(C[i]); w=i[(t>0)&np.isin(L[i],frm)&(nw|~new[i])&(new[i]|(not only))]; a=ar()[w].sum(); L[w]=to; touch[w]=True
    if b: brow[i[(t>0)&(L[i]==to)&~new[i]]]=b
    print(nm,"b" if b else "hair","added mm2",round(a,2))
poly("left",-2.2,6.3,0,[(-6.51,5.3),(-5.94,6.19),(-5.09,6.97),(-3.94,7.47),(-2.66,7.74),(-1.37,7.8),(-.09,7.69),(.77,7.51),(1.49,7.26),(1.94,6.76),(2.2,6.11),(2.17,5.59),(1.91,5.19),(1.49,5.0),(.77,4.94),(-.23,5.07),(-1.37,5.24),(-2.5,5.3),(-3.94,5.3),(-4.94,5.2),(-5.94,5.22)],[0],1,b=1)
poly("left",7.5,4.5,-15,[(3.71,4.53),(3.73,5.03),(3.84,5.6),(4.07,6.07),(4.43,6.36),(4.96,6.34),(5.64,6.2),(6.64,6.01),(7.64,5.63),(8.79,5.06),(9.8,4.4),(10.6,3.6),(11.1,2.7),(11.35,2.2),(10.6,2.45),(9.64,2.75),(8.5,3.17),(7.36,3.56),(6.21,3.89),(5.07,4.07),(4.07,4.17),(3.81,4.31)],[0],1,b=2)
poly("dad",-3,1.2,20,[(-7.75,-1.22),(-7.4,-.75),(-6.8,-.1),(-5.6,.85),(-5.0,1.5),(-4.0,2.06),(-3.0,2.3),(-1.9,2.46),(-.9,2.65),(0,2.72),(.85,2.6),(1.35,2.25),(1.65,1.8),(1.7,1.0),(1.5,.45),(1.26,.3),(.1,.33),(-1.3,.3),(-2.7,.2),(-3.7,0),(-4.7,-.27),(-5.7,-.56),(-6.7,-.89),(-7.5,-1.2)],[0],3,b=3)
poly("dad",5,-.8,-20,[(1.14,-.2),(1.14,.44),(1.36,1.01),(1.79,1.37),(2.43,1.51),(3.14,1.37),(4.14,.94),(5.14,.66),(6.29,.06),(7.14,-.63),(8,-1.41),(8.71,-2.27),(9.29,-3.34),(9.54,-3.99),(9.14,-3.77),(8.43,-3.23),(7.43,-2.7),(6.29,-2.13),(5.29,-1.63),(4.29,-1.17),(3.14,-.8),(2,-.6),(1.43,-.49)],[0],3,b=4)
poly("right",-6,1.5,20,[(-9.31,-1.76),(-9.31,-1.46),(-9.08,-.86),(-8.79,-.04),(-8.26,.93),(-7.37,1.67),(-6.17,2.27),(-4.83,2.72),(-3.64,3.02),(-2.44,3.24),(-1.84,3.24),(-1.32,2.94),(-1.15,2.0),(-1.25,1.08),(-2.44,.97),(-3.64,.9),(-4.83,.66),(-6.02,.26),(-6.92,-.12),(-7.81,-.64),(-8.56,-1.24),(-9.08,-1.66)],[0],1,b=5)
poly("right",5.5,2.2,-20,[(7.86,.43),(7.45,1.03),(6.85,1.93),(6.1,2.75),(5.2,3.49),(4.3,3.9),(3.27,4.09),(2.07,4.19),(1.03,4.13),(1.03,1.85),(2.37,1.93),(3.57,1.81),(4.76,1.55),(5.95,1.15),(6.85,.76),(7.45,.48)],[0],1,b=6)
poly("right",.5,3,0,[(.28,2.27),(.25,2.72),(.33,3.12),(.53,3.47),(.83,3.67),(1.28,3.83),(1.97,4.06),(2.87,4.15),(3.66,4.18),(3.66,1.83),(2.67,1.73),(1.77,1.63),(1.08,1.61),(.68,1.73),(.43,1.97)],[0],1,b=6)
poly("left",2,11,0,[(.37,10.37),(.42,10.22),(1.08,10.2),(2.19,10.27),(3.31,10.51),(4.43,10.77),(5.92,10.96),(5.92,11.7),(2.0,11.63),(1.45,11.26),(.8,10.74)],[0],1,dep_=1.2)
poly("left",5,11,-35,[(-.95,10.35),(-.78,10.26),(.06,10.3),(1.09,10.48),(2.95,10.71),(4.81,11.13),(6.67,11.56),(8.53,12.12),(10.02,12.47),(10.96,12.62),(10.96,13.4),(6.7,12.6),(3,11.9),(0,11.3),(-.8,10.8)],[0],1,dep_=1.)
# ---- found on the leak sheets of the finished print mesh: brow tails seen from above, brow 5 underside
poly("dad",-6,1,35,[(-7.00,-2.92),(-6.68,-2.47),(-6.05,-2.11),(-4.96,-1.65),(-3.88,-1.20),(-2.79,-0.84),(-1.71,-0.62),(-1.70,-1.59),(-3.90,-2.29),(-6.00,-2.89),(-6.80,-3.04)],[0],3,b=3,el=40)
poly("right",-8,-1,35,[(-9.37,-1.70),(-9.21,-1.42),(-8.83,-1.10),(-8.29,-0.77),(-7.75,-0.45),(-6.99,-0.18),(-6.34,-0.07),(-5.58,0.04),(-5.60,-0.69),(-7.70,-1.19),(-8.40,-1.59),(-9.10,-1.94),(-9.35,-1.79)],[0],1,b=5,el=40)
poly("right",-7,1,-40,[(-8.40,1.54),(-7.93,0.72),(-7.93,-0.09),(-8.33,-0.09)],[0],1,b=5,el=-30,y=-2)
# ---- brow side walls: steep faces beside the traced brow
A=ar(); N_=nrm(V,F); C=V[F].mean(1); col={3:3,4:3}
for b in range(1,7):
    S_=np.flatnonzero(brow==b); c=C[S_].mean(0); q=np.flatnonzero(np.linalg.norm(C-c,axis=1)<9); d=cKDTree(C[S_]).query(C[q])[0]; ink=brow[q]==b; far=(d>1.2)&(d<2.6)&(L[q]==0)&~new[q]; T=cKDTree(C[q[far]]); _,k=T.query(C[q],k=60); base=(N_[q[far]][k]*A[q[far]][k][...,None]).sum(1); base/=np.linalg.norm(base,axis=1,keepdims=True)
    steep=(N_[q]*base).sum(1)<np.cos(np.radians(26)); ok=ink|(steep&(d<.22)&(L[q]==0)&~new[q]); x,y=adj(q); on=ink.copy()
    for _ in range(80):
        n=on.copy(); n[x]|=on[y]&ok[x]; n[y]|=on[x]&ok[y]
        if (n==on).all(): break
        on=n
    add=q[on&(L[q]==0)]; L[add]=col.get(b,1); touch[add]=True; brow[q[on]]=b; print("brow",b,"wall added",A[add].sum().round(2))
# ---- trims: brow 1 underside drips, rim spill on the nose side, stepped inner wall of the rim (traced at yaw -50)
poly("left",-.1,4.9,0,[(-1.6,5.24),(-.9,5.09),(0,4.98),(.7,4.91),(1.35,4.95),(1.35,4.45),(0,4.62),(-1.6,4.86)],[1],0)
RO=[(1.8,.65),(1.78,0),(1.82,-.7),(1.93,-1.5),(2.05,-2.2),(2.3,-2.9),(2.65,-3.4),(3.1,-3.85),(3.6,-4.2)]
poly("left",3,-2,-20,RO+[(3.87,-4.3),(4.05,-4.9),(3.2,-4.8),(2.2,-4),(1.5,-2.8),(1.2,-1),(1.2,.65)],[1],0); poly("left",3,-2,-20,RO+[(3.6,-3.9),(2.6,-2.4),(2.4,-1),(2.4,.65)],[0],1,nw=True)
poly("left",1,11,0,[(.28,7.9),(.34,7.72),(.32,7.32),(.45,7.08),(1,6.9),(2.6,7.3),(2.5,7.9),(1,8.1)],[0],1,dep_=.9,el=50)
poly("left",-5,5,0,[(-7.38,3.32),(-7.15,3.5),(-6.5,3.56),(-5.9,3.58),(-5.9,3.0),(-6.5,2.6),(-6.95,2.9)],[0],1,el=50)
poly("hands",0,-3,0,[(-1.38,-3.65),(-.97,-3.12),(-.82,-2.85),(-.52,-3.27),(-.1,-3.62),(.3,-3.75),(.75,-3.68),(.75,-4.15),(-1.42,-4.2)],[0],1,dep_=.5,el=-50)
IN=[(1.95,1.48),(1.62,1.15),(1.36,.75),(1.22,.2),(1.15,-.5),(1.13,-1.5),(1.17,-2.2),(1.4,-2.85),(1.8,-3.33)]
poly("left",3,-2,-50,IN+[(2.3,-3.1),(2.2,1.4)],[1],0,nw=True); poly("left",3,-2,-50,IN+[(.9,-3.33),(.6,-2),(.6,1.2),(1.5,1.6)],[0],1,nw=True)
poly("right",5.5,2.2,0,[(1.5,1.6),(2.7,1.71),(3.7,1.8),(4.4,1.8),(5.3,1.66),(6.2,1.4),(7.2,1.1),(7.8,.85),(7.8,.5),(6.4,.9),(4,1.3),(1.5,1.2)],[1],0)
poly("right",9.3,6,0,[(9.1,9.9),(9.2,8.6),(9.31,7.6),(9.4,6.5),(9.4,5.5),(9.7,5.5),(9.7,9.9)],[0],1,dep_=1.)
poly("dad",-10,6,0,[(-8.82,9.4),(-9.32,8.1),(-9.57,7.2),(-9.75,6.2),(-9.92,5),(-10.07,4),(-10.2,3.3),(-10.7,3.3),(-9.5,9.4)],[0],3,dep_=1.)
# ---- the hook under the hair tip (the el 50 outline ran on to the forehead) and the inner edge of the arm beside dad
poly("left",.5,9,0,[(0.10,10.25),(0.35,10.22),(0.89,10.17),(1.69,10.20),(2.50,10.27),(2.50,9.20),(0.10,9.20)],[1],0)
poly("left",13,4,-35,[(13.45,4.66),(13.60,4.91),(14.00,4.88),(14.38,5.35),(14.92,5.62),(15.36,6.06),(15.79,6.38),(16.00,6.49),(16.00,6.01),(15.40,5.51),(14.90,4.91),(14.40,4.41),(14.00,4.21),(13.60,4.41)],[0],1,nw=True,el=40,only=1)
# ---- small islands on the heads
A=ar(); C=V[F].mean(1); h=np.flatnonzero((C[:,2]>113)&(C[:,1]<2)); u,v=adj(h); same=L[h[u]]==L[h[v]]; n_,cc=connected_components(sp.coo_matrix((np.ones(same.sum()),(u[same],v[same])),(len(h),)*2),False); ca=np.bincount(cc,A[h]); a,b=u[~same],v[~same]; nb={}
for p,r in ((a,b),(b,a)):
    for i_ in np.flatnonzero(ca[cc[p]]<.6): nb.setdefault(cc[p[i_]],[]).append(L[h[r[i_]]])
fi=np.unique(cc,return_index=True)[1]; tot=0
for k,w_ in nb.items():
    if L[h[fi[k]]]==2: continue
    to=np.bincount(w_).argmax(); f_=h[cc==k]; L[f_]=to; touch[f_]=True; tot+=ca[k]
print("small islands mm2",round(tot,2))
# ---- smooth only the edges that were touched (crease pins off); eyes, teeth and everything else stay
for s,dr in ((.25,.22),(.18,.16)):
    C=V[F].mean(1); free=cKDTree(C[touch]).query(C,distance_upper_bound=.9,workers=-1)[0]<.9; eye=cKDTree(C[(L==2)&(C[:,2]>113)]).query(C,distance_upper_bound=.8,workers=-1)[0]<.8; free&=~eye
    V,F,L,p=EC.cut_region(V,F,L,free,sigma=s,drift=dr,band=max(.6,2.6*s),crease_deg=181.,valley_k0=0); touch=touch[p]
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); k=e[:,0]*(len(V)+1)+e[:,1]; print("faces",len(F),"bad edges",(np.unique(k,return_counts=True)[1]!=2).sum())
np.savez(sys.argv[3],v=V,f=F.astype(np.int32),l=L.astype(np.int16))
