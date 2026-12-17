"""leak-sheet fixes (head frame): tooth tops under the lip + lip specks, hair fold beside each ear, ponytail speck, single flecks on the lashes.  c_fix.py IN OUT"""
import sys, numpy as np; from common import *
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); rgb=z["frgb"].astype(float); prot=z["protect"].copy(); C=V[F].mean(1)
nn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); A=np.linalg.norm(nn,axis=1)/2; nn/=np.maximum(2*A,1e-12)[:,None]
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); t=np.tile(np.arange(len(F)),3); k=e[:,0]*(len(V)+1)+e[:,1]; q=np.argsort(k); k=k[q]; t=t[q]; m=k[1:]==k[:-1]; a,b=t[:-1][m],t[1:][m]
def comp(s): s=s[a]&s[b]; c=connected_components(coo_matrix((np.ones(s.sum()),(a[s],b[s])),(len(F),)*2),False)[1]; return c,np.bincount(c,A)
# teeth: the clay surface behind the lips = connected from the front teeth over faces that do not face down (lip underside) and are bright in the texture
box=(C[:,0]>-9)&(C[:,0]<14)&(C[:,2]>-25.5)&(C[:,2]<-17.5)&(C[:,1]<14); w=L==2; cc,ar=comp(w&box); main=cc==np.argmax(np.bincount(cc[w&box],A[w&box])); sp=w&box&~main; print("lip specks -> skin",A[sp].sum().round(2)); L[sp]=0; prot[sp]=False
wt=(rgb.min(1)>125)&(rgb.max(1)-rgb.min(1)<75); cand=box&wt&(nn[:,1]<-.15)|(main&box); c2,_=comp(cand); tr=(c2==np.bincount(c2[main&box]).argmax())&(L!=2); print("tooth clay -> white",A[tr].sum().round(2)); L[tr]=2; prot[tr]=True
# ponytail speck, any white island on the hair side behind the face
cc,ar=comp(w&(C[:,1]>40)); s=(L==2)&(C[:,1]>40)&(C[:,2]<-30)&(ar[cc]<3)&(C[:,0]<-10); print("pony speck -> hair",A[s].sum().round(2)); L[s]=1
# hair fold beside the ear: skin faces in a small box that lie ON the sideburn lock (clay hump), reached from the hair without crossing the crease to the ear
from qa_az import render as RD; from scipy import ndimage as ndi; import cv2
E=RD.EmbreeIds(V,F)
def fold(c,yaw,P,ppm=40,hw=6.):       # P = pixels of work/ears.jpg tiles (64.4 px/mm, centre 322), whole triangles (hidden fold, no new cut)
    c=np.array(c,float); P=(np.array(P,float)-322)/64.4; ids,fr=RD.ortho(E,None,RD.view_dir(yaw,0),c,hw,hw,ppm); i0=np.clip(ids,0,None); d=np.where(ids>=0,(C[i0]-c)@fr["d"],99); m=np.zeros(ids.shape,"u1"); cv2.fillPoly(m,[np.c_[(P[:,0]+hw)*ppm,(hw+P[:,1])*ppm].round().astype(np.int32)],1)
    near=np.flatnonzero(np.linalg.norm(C-c,axis=1)<9); q=RD.project(fr,C[near]).round().astype(int); k=(q>=0).all(1)&(q<ids.shape[0]).all(1); near,q=near[k],q[k]; h=(m[q[:,1],q[:,0]]>0)&((C[near]-c)@fr["d"]<ndi.minimum_filter(d,3)[q[:,1],q[:,0]]+.35)&(L[near]==0); w=near[h]
    print("ear fold -> hair",A[w].sum().round(2)); L[w]=1
fold((-25,16,-6),130,[(0,285),(60,315),(110,335),(120,358),(102,377),(62,386),(30,405),(0,414),(-50,425),(-50,270)])
fold((29,18,-5),-150,[(505,105),(488,150),(474,205),(500,250),(530,290),(532,275),(526,210),(516,140)])
cc,ar=comp(L==0); s=(L==0)&(ar[cc]<1.2)&(C[:,1]>12); print("slivers at the ear -> hair",A[s].sum().round(2)); L[s]=1
# lash flecks: skin islands under 0.5 mm2 inside black
cc,ar=comp(L==0); s=(L==0)&(ar[cc]<.5)&(C[:,1]<12); print("flecks -> black",A[s].sum().round(2)); L[s]=3
D={k:z[k] for k in z.files}; D["l"]=L; D["protect"]=prot; np.savez(sys.argv[2],**D)
