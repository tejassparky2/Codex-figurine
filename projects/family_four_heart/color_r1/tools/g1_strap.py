"""strap edge from the clay height (top-hat on an orthographic camera turned 20 deg), cut conforming; plus skin slivers < 0.45 mm
between two black parts on the heads -> black.  g1_strap.py IN OUT"""
import sys, numpy as np, cv2; from common import *
from scipy import ndimage as ndi; from scipy.spatial import cKDTree
from qa_az import render as RD; from pipeline.conforming_cut import split
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); rgb=z["frgb"]; prot=z["protect"].copy()
ppm=40; hw=13.; c=np.array([7.,-12,86.]); E=RD.EmbreeIds(V,F); ids,fr=RD.ortho(E,None,RD.view_dir(20,0),c,hw,hw,ppm); ok=ids>=0; i0=np.clip(ids,0,None); d=-((V[F].mean(1)[i0]-c)@fr["d"]); d[~ok]=d[ok].min(); d=cv2.medianBlur(d.astype(np.float32),5)
k=lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(r*ppm)+1,)*2)
rel=cv2.GaussianBlur(d-cv2.morphologyEx(d,cv2.MORPH_OPEN,k(1.9)),(0,0),2); bg=(L[i0]==7)&ok; lb,n=ndi.label(bg); bg=lb==np.bincount(lb[lb>0]).argmax()
m=(rel>.22)&(cv2.dilate(bg.astype("u1"),k(.25))>0); m=cv2.morphologyEx(cv2.morphologyEx(m.astype("u1"),cv2.MORPH_CLOSE,k(.3)),cv2.MORPH_OPEN,k(.5))>0; lb,n=ndi.label(m); m=lb==np.bincount(lb[lb>0]).argmax()
rows=np.flatnonzero(m.any(1)); R_=np.array([np.flatnonzero(m[r])[-1] for r in rows]); wd=m[rows].sum(1); zr=c[2]+hw-(rows+.5)/ppm; w0=np.median(wd[(zr>84)&(zr<92)]); print("strap width mm",round(w0/ppm,2))
R_=ndi.median_filter(R_,41); 
for r,x in zip(rows,R_):
    if c[2]+hw-(r+.5)/ppm>88: m[r,:max(0,int(x-w0*1.06))]=False          # the hair over the strap must not widen it
s=ndi.gaussian_filter(np.clip((ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m))/ppm,-1.5,1.5),.12*ppm)
g=np.clip(120+rel*250,0,255).astype("u1"); g=np.repeat(g[...,None],3,-1); g[(s>0)^ndi.binary_erosion(s>0)]=(255,0,0); g[bg^ndi.binary_erosion(bg)]=(0,120,255); cv2.imwrite(W+"strap.jpg",g[...,::-1])
yd=ndi.maximum_filter(d,9)
def fld(P):
    xy=RD.project(fr,P); v=ndi.map_coordinates(s,[xy[:,1],xy[:,0]],order=1,cval=np.nan); q=-((P-c)@fr["d"]); v[(q<ndi.map_coordinates(yd,[xy[:,1],xy[:,0]],order=0,cval=-99)-1.2)|(P[:,2]<76)|(P[:,2]>98.5)|(P[:,1]>0)]=np.nan; return v
sv=np.full(len(V),np.nan); q=np.abs(V-c).max(1)<14; sv[q]=fld(V[q]); sv[np.abs(sv)>.6]=np.nan
V,F,(L,rgb,prot),*_=split(V,F,sv,[L,rgb,prot]); C=V[F].mean(1); i=np.flatnonzero(np.abs(C-c).max(1)<14); t=fld(C[i]); A=lambda j: (np.linalg.norm(np.cross(V[F[j,1]]-V[F[j,0]],V[F[j,2]]-V[F[j,0]]),axis=1)/2).sum().round(1)
off=i[(t<=0)&(L[i]==7)]; on=i[(t>0)&np.isin(L[i],[0,1])]; print("strap: spill -> shirt",A(off),"mm2; shirt -> strap",A(on)); L[off]=1; L[on]=7; prot[i[np.abs(np.nan_to_num(t,nan=9))<.4]]=True
c2=np.array([7.,-12,91]); f2=RD.ortho(E,None,RD.view_dir(25,0),c2,1,1,10)[1]; u=(C-c2)@f2["s"]      # top end under the hair: left edge read off the clay (z3.jpg)
w=(L==7)&(C[:,2]>90)&(C[:,2]<96)&(C[:,1]<2)&(C[:,0]<12)&((u<-1.95)|(C[:,2]>94.75)); w&=u>-6; print("strap top flare -> black",A(np.flatnonzero(w)),"u range",u[w].min().round(1) if w.any() else 0); L[w]=1; prot|=(np.abs(u+1.95)<.5)&(np.abs(C[:,2]-92.5)<2.5)&(C[:,1]<2)&(C[:,0]<12)
for nm,c in HD.items():                                                # closing of black against skin, 3D
    i=np.flatnonzero((np.abs(C[:,0]-c[0])<12)&(np.abs(C[:,2]-c[2]-1)<9)&(C[:,1]<c[1]+9)); sk=i[L[i]==0]; bk=i[L[i]==1]
    d1=cKDTree(C[bk]).query(C[sk])[0]; deep=sk[d1>.24]; near=sk[d1<=.24]; d2=cKDTree(C[deep]).query(C[near])[0]; w=near[d2>.3]; print(nm,"skin slivers -> black",A(w)); L[w]=1
np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=L,frgb=rgb,protect=prot,parent=np.arange(len(F)))
