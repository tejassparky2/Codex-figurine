"""second leak round, for 180 mm (head frame): hair fold beside each ear traced on the clay and cut along the line, temple hairline smoothed, tooth bottoms smoothed, lash tips black.  d_fix.py IN OUT"""
import sys, numpy as np, cv2; from common import *; import edge_cut as EC
from scipy import ndimage as ndi; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from qa_az import render as RD; from pipeline.conforming_cut import split
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); rgb=z["frgb"]; prot=z["protect"].copy()
def area(): return np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
def trace(c,yaw,line,top,hw=6.,ppm=60,band=1.6):    # line = pixels of the 644 px zoom tile (12 mm); above it hair, below it skin, only within `band` mm of the line, visible surface of the ear piece
    global V,F,L,rgb,prot
    c=np.array(c,float); C=V[F].mean(1); k=np.flatnonzero(np.linalg.norm(C-c,axis=1)<11); f=F[k]; cc=connected_components(coo_matrix((np.ones(3*len(f)),(np.r_[f[:,0],f[:,1],f[:,2]],np.r_[f[:,1],f[:,2],f[:,0]])),(len(V),)*2),False)[1][f[:,0]]; k=k[cc==np.bincount(cc).argmax()]
    ids,fr=RD.ortho(RD.EmbreeIds(V,F[k]),None,RD.view_dir(yaw,0),c,hw,hw,ppm); n=ids.shape[0]; ok=ids>=0; d=np.where(ok,(V[F[k[np.clip(ids,0,None)]]].mean(2)-c)@fr["d"],99)
    s=n/644.; P=np.array(line,float); from scipy.interpolate import splprep,splev; tck,_=splprep(P.T,s=len(P)*2.5); P=np.array(splev(np.linspace(0,1,200),tck)).T
    M=np.zeros((n,n),"u1"); cv2.fillPoly(M,[(np.r_[P,np.array(top,float)]*s).round().astype(np.int32)],1); m=M>0; sd=(ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m))/ppm
    ln=np.zeros((n,n),"u1"); cv2.polylines(ln,[(P*s).round().astype(np.int32)],False,1); dl=ndi.distance_transform_edt(ln==0)/ppm; sd=np.where(dl<band,np.where(m,dl,-dl),np.nan); dm=ndi.minimum_filter(d,5)
    def samp(Q):
        q=RD.project(fr,Q); i=q.round().astype(int); g=(i>=2).all(1)&(i<n-2).all(1); o=np.full(len(Q),np.nan); j=i[g]; dep=(Q[g]-c)@fr["d"]; v=ndi.map_coordinates(np.nan_to_num(sd,nan=9),[q[g,1],q[g,0]],order=1); v[(v>5)|(dep>dm[j[:,1],j[:,0]]+.45)]=np.nan; o[g]=v; return o
    vv=np.zeros(len(V),bool); vv[F[k].ravel()]=True; sv=np.full(len(V),np.nan); sv[vv]=samp(V[vv]); sv[np.abs(sv)>.6]=np.nan
    C0=c; V,F,(L,rgb,prot),*_=split(V,F,sv,[L,rgb,prot]); C=V[F].mean(1); k=np.flatnonzero(np.linalg.norm(C-c,axis=1)<9); q=samp(C[k]); A=area(); a=k[(q>0)&(L[k]==0)]; pe=RD.project(fr,C[k])/n*644; en=np.minimum(np.linalg.norm(pe-P[0],axis=1),np.linalg.norm(pe-P[-1],axis=1)); b=k[(q<0)&(q>-.45)&(L[k]==1)&(en>75)]; print("ear trace",yaw,"-> hair",A[a].sum().round(2),"-> skin",A[b].sum().round(2)); L[a]=1; L[b]=0
trace((-26,21,-4),90,[(48,185),(62,215),(76,240),(95,320),(125,385),(170,440),(215,480),(260,498),(310,502),(350,495),(378,480)],[(378,380),(200,300),(110,180)])
trace((28,20,-4),-90,[(340,403),(380,395),(430,383),(480,365),(530,335),(580,295),(620,245),(640,208)],[(560,180),(400,250),(330,340)])
# lash tips: spikes that stand out of the lid, next to the black
from scipy.spatial import cKDTree
C=V[F].mean(1); A=area(); m=np.flatnonzero((np.abs(C[:,0])<26)&(np.abs(C[:,2])<8)&(C[:,1]<16)); N_=np.cross(V[F[m,1]]-V[F[m,0]],V[F[m,2]]-V[F[m,0]]); T=cKDTree(C[m]); nb=T.query_ball_point(C[m],.75); wt=A[m]
P_=C[m]; mu=np.array([np.average(P_[q],axis=0,weights=wt[q]) for q in nb]); out=mu-P_; h=np.linalg.norm(out,axis=1); out_n=N_/np.maximum(np.linalg.norm(N_,axis=1),1e-9)[:,None]; cv=-out[:,1]*-1      # tip = stands in front of the mean of its surroundings
tb=cKDTree(C[m][L[m]==3]).query(P_)[0]; sp=m[(L[m]==0)&(out[:,1]>.16)&(tb<.9)&((P_[:,0]<-13.5)|(P_[:,0]>17.))&(P_[:,2]>-1.5)&(P_[:,2]<4.)]; print("lash tips -> black",A[sp].sum().round(2)); L[sp]=3
# smoothing, region by region
def reg(name,fn,**k):
    global V,F,L,rgb,prot
    n0=len(F); V,F,L,p=EC.cut_region(V,F,L.astype(np.int16),fn(V[F].mean(1)),crease_deg=181.,valley_k0=0,log=lambda *a:None,**k); rgb=rgb[p]; prot=prot[p]; print(name,n0,"->",len(F))
reg("temples",lambda C:(C[:,1]<26)&(C[:,2]>-4)&(C[:,2]<32)&~((np.abs(C[:,0]-1.5)<22.5)&(C[:,2]<11))&(C[:,0]>-32)&(C[:,0]<30),sigma=.8,drift=.75,band=2.4,pairs={(0,1)})
reg("ears",lambda C:((np.linalg.norm(C-[-26,20,-6],axis=1)<8)|(np.linalg.norm(C-[28,20,-6],axis=1)<8)),sigma=.22,drift=.3,band=.9,pairs={(0,1)})
reg("teeth",lambda C:(np.abs(C[:,0]-2.5)<12.5)&(np.abs(C[:,2]+21.5)<4)&(C[:,1]<14),sigma=.16,drift=.2,band=.7,pairs={(0,2)})
# specks
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); t=np.tile(np.arange(len(F)),3); kk=e[:,0]*(len(V)+1)+e[:,1]; o=np.argsort(kk); kk=kk[o]; t=t[o]; g=kk[1:]==kk[:-1]; a,b=t[:-1][g],t[1:][g]; s=L[a]==L[b]; A=area(); cc=connected_components(coo_matrix((np.ones(s.sum()),(a[s],b[s])),(len(F),)*2),False)[1]; ar=np.bincount(cc,A); d=ar[cc[a]]<.45; d2=ar[cc[b]]<.45; n=0
new=L.copy()
for x,y_ in ((a[d&~d2&~s],b[d&~d2&~s]),(b[d2&~d&~s],a[d2&~d&~s])): new_c=dict(zip(cc[x],L[y_])); q=np.isin(cc,list(new_c)); n+=A[q].sum(); new[q]=[new_c[c] for c in cc[q]]
L=new; print("specks under 0.45 mm2 merged",round(n,2)); np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=L,frgb=rgb,protect=prot)
