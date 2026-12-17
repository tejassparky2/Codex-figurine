"""cut the designed shapes into the mesh (conforming cut on each shape's signed distance) and paint them.  f3_apply.py IN.npz OUT.npz"""
import sys, numpy as np
from scipy import ndimage as ndi
from common import *
from pipeline.conforming_cut import split
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16); rgb=z["frgb"]; par=np.arange(len(F)); S=np.load(W+"f2_shapes.npz"); ppm=float(S["ppm"]); half=float(S["half"])
prot=np.zeros(len(F),bool)
def samp(img,P,c,order=1,cval=np.nan):
    return ndi.map_coordinates(img,[(half-(P[:,2]-c[2]))*ppm-.5,(P[:,0]-c[0]+half)*ppm-.5],order=order,mode="constant",cval=cval)
def nrm(m):
    a,b,q=V[F[m,0]],V[F[m,1]],V[F[m,2]]; n=np.cross(b-a,q-a); return n[:,1]/np.maximum(np.linalg.norm(n,axis=1),1e-12)
for nm in HD:
    c=S[nm+"_c"]; y=S[nm+"_y"].astype(float); yf=np.nan_to_num(y,nan=99); ymin=ndi.minimum_filter(yf,int(.3*ppm)); yb=yf
    def field(k,P,depth):
        s=samp(S[nm+"_"+k].astype(float),P,c); d=P[:,1]-samp(ymin,P,c,order=0); s[~(d<depth)]=np.nan; return s
    win=lambda P:(np.abs(P[:,0]-c[0])<half-.1)&(np.abs(P[:,2]-c[2])<half-.1)&(P[:,1]<c[1]+18)
    def cut(k,depth):
        global V,F,L,rgb,par,prot
        s=np.full(len(V),np.nan); m=win(V); s[m]=field(k,V[m],depth); s[np.abs(s)>.5]=np.nan
        V,F,(L,rgb,par,prot),n,*_=split(V,F,s,[L,rgb,par,prot])
        C=V[F].mean(1); q=np.full(len(F),np.nan); m=win(C); q[m]=field(k,C[m],depth); return np.nan_to_num(q,nan=-9.)
    q_=1.5 if nm=="girl" else .8; D=dict(O=q_,I=q_,C=q_,L=1.3,B=2.5,G=.9)
    for k in "OICLB"+("G" if nm=="boy" else ""): q=cut(k,D[k])
    C=V[F].mean(1); m=np.flatnonzero(win(C)); Q={k:np.nan_to_num(field(k,C[m],D[k]),nan=-9.) for k in "OICLBG"}
    old=L[m]; l=old.copy()
    blk=np.isin(old,[1,2,3,6,7,8,9]); G=Q["G"]>0; nearG=Q["G"]>-.12
    isrim=(old==6)&(samp(S[nm+"_K"].astype(float),C[m],c,order=0,cval=0)>.5)&((C[m,1]-samp(ymin,C[m],c,order=0)<1.15)|(nrm(m)>.15))&(C[m,1]-samp(ymin,C[m],c,order=0)<3.0) if nm=="boy" else np.zeros(len(m),bool)
    eye=(Q["O"]>-1.3)&(samp(S[nm+"_O"].astype(float),C[m],c)>-1.3)
    hairy=np.zeros(len(m),bool)
    brw=(samp(S[nm+"_B"].astype(float),C[m],c,cval=-9)>-1.1)&~hairy&(C[m,1]<c[1]+9)
    # in the left man the rim passes over both zones: what is in front of the face by the rim's height stays black
    if nm=='mom': brw&=(C[m,0]-c[0])<np.interp(-(C[m,2]-c[2]),[-10,-6.5,-4.9,-3.6],[7.2,9.05,9.95,10.65])-.05
    front=C[m,1]-samp(ymin,C[m],c,order=0)
    e0=(eye|brw)&blk&~isrim; l[e0]=0
    if nm=="boy": l[(old==6)&~isrim&~G]=np.where((C[m,1]<c[1]+1)&(C[m,0]-c[0]<11.6)&(C[m,0]-c[0]>-9),0,6)[(old==6)&~isrim&~G]
    l[Q["B"]>0]=1; l[Q["L"]>0]=1; l[Q["O"]>0]=2; l[(Q["O"]>0)&(Q["I"]>0)]=1; l[(Q["O"]>0)&(Q["I"]>0)&(Q["C"]>0)]=2
    l[G]=6; L[m]=l; prot[m[(Q["O"]>-.6)|(Q["L"]>-.2)|(Q["B"]>-.2)|(Q["G"]>-.1)]]=True
    print(nm,"faces",len(F),"changed",int((l!=old).sum()),flush=True)
np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=L,frgb=rgb,parent=par,protect=prot)
