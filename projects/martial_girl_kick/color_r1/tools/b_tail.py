"""brow tails from the side: the front camera trims them, so the outer half is cut again from yaw +-50 along the dark brow texture.  b_tail.py IN OUT (head frame)"""
import sys, numpy as np, cv2; from common import *; from scipy import ndimage as ndi
from qa_az import render as RD; from pipeline.conforming_cut import split
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); rgb=z["frgb"]; prot=z["protect"].copy(); PPM=45; hw=10.; dbg=[]
for sx,yaw,c,x0 in ((-1,50,(-16,-2,6),-12.5),(1,-50,(19.5,-2,7),15.5)):
    c=np.array(c,float); ids,fr=RD.ortho(RD.EmbreeIds(V,F),None,RD.view_dir(yaw,0),c,hw,hw,PPM); ok=ids>=0; i0=np.clip(ids,0,None); P=V[F[i0]].mean(2); d=np.where(ok,(P-c)@fr["d"],99); dn=ndi.minimum_filter(d,5)
    tex=cv2.medianBlur(rgb[i0].astype("u1"),5).max(-1); zone=ok&(P[...,2]>2.6)&(P[...,2]<10.5)&(P[...,0]*sx>-99)&(np.abs(P[...,0]-c[0])<9)&(P[...,1]<14)
    br=zone&((tex<135)|(L[i0]==1)); br&=~((P[...,2]<4.4)&(np.abs(P[...,0])<np.abs(c[0])+1.2)); br=ndi.binary_opening(ndi.binary_closing(br,iterations=8),iterations=7); lb,k=ndi.label(br); seed=(L[i0]==1)&zone; m=lb==np.bincount(lb[seed&br]).argmax()
    s=ndi.gaussian_filter(np.clip((ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m))/PPM,-1,1),.07*PPM)
    def fld(X):
        q=RD.project(fr,X); t=ndi.map_coordinates(s,[q[:,1],q[:,0]],order=1,cval=np.nan); t[(X-c)@fr["d"]>ndi.map_coordinates(dn,[q[:,1],q[:,0]],order=0,cval=-99)+1.5]=np.nan; t[X[:,0]*sx<np.abs(x0)]=np.nan; return t
    sv=np.full(len(V),np.nan); w=np.linalg.norm(V-c,axis=1)<14; t=fld(V[w]); t[np.abs(t)>.5]=np.nan; sv[w]=t; V,F,(L,rgb,prot),*_=split(V,F,sv,[L,rgb,prot])
    C=V[F].mean(1); i=np.flatnonzero(np.linalg.norm(C-c,axis=1)<14); t=np.nan_to_num(fld(C[i]),nan=-9.); A=np.linalg.norm(np.cross(V[F[i,1]]-V[F[i,0]],V[F[i,2]]-V[F[i,0]]),axis=1)/2
    a=(t>0)&(L[i]==0); b=(t<=0)&(t>-1)&(L[i]==1)&(C[i,2]<10.5); print("tail",sx,"added",A[a].sum().round(2),"removed",A[b].sum().round(2)); L[i[a]]=1; L[i[b]]=0; prot[i[t>-.3]]=True
np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=L,frgb=rgb,protect=prot,parent=np.arange(len(F)))
