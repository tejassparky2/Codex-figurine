"""cut the designed shapes into the mesh (conforming cut on each shape's signed distance) and paint them.  f3_apply.py IN.npz OUT.npz"""
import sys, numpy as np
from scipy import ndimage as ndi
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R,R+"/scripts"]
from pipeline.conforming_cut import split
W=R+"/projects/birthday_dad_three_men/color_r1/work/"
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16); rgb=z["frgb"]; par=np.arange(len(F)); S=np.load(W+"f2_shapes.npz"); ppm=float(S["ppm"]); half=float(S["half"])
prot=np.zeros(len(F),bool)
def samp(img,P,c,order=1,cval=np.nan):
    return ndi.map_coordinates(img,[(half-(P[:,2]-c[2]))*ppm-.5,(P[:,0]-c[0]+half)*ppm-.5],order=order,mode="constant",cval=cval)
BROW={"left":1,"dad":3,"right":1}
for nm in ("left","dad","right"):
    c=S[nm+"_c"]; y=S[nm+"_y"].astype(float); yf=np.nan_to_num(y,nan=99); ymin=ndi.minimum_filter(yf,int(.3*ppm)); yb=yf
    def field(k,P,depth):
        s=samp(S[nm+"_"+k].astype(float),P,c); d=P[:,1]-samp(ymin,P,c,order=0); s[~(d<depth)]=np.nan; return s
    win=lambda P:(np.abs(P[:,0]-c[0])<half-.1)&(np.abs(P[:,2]-c[2])<half-.1)&(P[:,1]<c[1]+18)
    def cut(k,depth):
        global V,F,L,rgb,par,prot
        s=np.full(len(V),np.nan); m=win(V); s[m]=field(k,V[m],depth); s[np.abs(s)>.5]=np.nan
        V,F,(L,rgb,par,prot),n,*_=split(V,F,s,[L,rgb,par,prot])
        C=V[F].mean(1); q=np.full(len(F),np.nan); m=win(C); q[m]=field(k,C[m],depth); return np.nan_to_num(q,nan=-9.)
    D=dict(O=.8,I=.8,C=.8,L=1.0,B=2.5,G=.9)
    for k in "OICLB"+("G" if nm=="left" else ""): q=cut(k,D[k])
    C=V[F].mean(1); m=np.flatnonzero(win(C)); Q={k:np.nan_to_num(field(k,C[m],D[k]),nan=-9.) for k in "OICLBG"}
    old=L[m]; l=old.copy()
    blk=np.isin(old,[1,2,3]); G=Q["G"]>0; nearG=Q["G"]>-.12
    isrim=(old==1)&(samp(S[nm+"_K"].astype(float),C[m],c,order=0,cval=0)>.5)&(C[m,1]-samp(ymin,C[m],c,order=0)<3.0) if nm=="left" else np.zeros(len(m),bool)
    eye=(Q["O"]>-1.3)&(samp(S[nm+"_O"].astype(float),C[m],c)>-1.3)
    hairy=(np.abs(C[m,0]-c[0])>9.2)
    brw=(samp(S[nm+"_B"].astype(float),C[m],c,cval=-9)>-1.1)&~hairy&(C[m,1]<c[1]+9)
    # in the left man the rim passes over both zones: what is in front of the face by the rim's height stays black
    front=C[m,1]-samp(ymin,C[m],c,order=0)
    e0=(eye|brw)&blk&~isrim; l[e0]=0
    if nm=="dad": l[(old==1)&(C[m,2]>108)&(np.abs(C[m,0]-c[0])<11.5)&(C[m,1]<0)&~((C[m,0]<-10.3)&(C[m,2]<118))]=0   # dad has no black on his head
    l[Q["B"]>0]=BROW[nm]; l[Q["L"]>0]=1; l[Q["O"]>0]=2; l[(Q["O"]>0)&(Q["I"]>0)]=1; l[(Q["O"]>0)&(Q["I"]>0)&(Q["C"]>0)]=2
    l[G]=1; L[m]=l; prot[m[(Q["O"]>-.6)|(Q["B"]>-.2)|(Q["G"]>-.1)]]=True
    print(nm,"faces",len(F),"changed",int((l!=old).sum()),flush=True)
np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=L,frgb=rgb,parent=par,protect=prot)
