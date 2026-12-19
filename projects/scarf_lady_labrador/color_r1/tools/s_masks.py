"""SCULPT masks for her face (owner 2026-12-19 "make her eyes eyebrows everything follow sculpt"): every feature = a piece of the clay
relief (frame depth minus a gaussian), never a drawn shape.  lash = proud bead ridge, white = the recess between the lids, brow = proud
pad, each inside a LOOSE zone (zones only pick which piece; edges come from the relief zero line).  Iris = ellipse clipped by the white.
s_masks.py OUT.npz OUT.jpg   (grid of f_semi: centre (4,-1), half 13 mm, PPM 60 -> here PPM 120 on a 15 x 10 mm window)"""
import sys,numpy as np,cv2; from scipy import ndimage as ndi; from common import *; from heads import fr; from qa_az import render as RD
o,M=fr("her"); z=np.load(J+"/intake/mesh.npz"); V=(z["v"].astype(float)-o)@M.T; F=z["f"].astype(np.int64)
PPM=120; CX,CZ,HX,HZ=4.,4.,8.,5.   # window x -4..12, z -1..9
ids,_=RD.ortho(RD.EmbreeIds(V,F),None,RD.view_dir(0,0),np.array([CX,0,CZ]),HX,HZ,PPM); ok=ids>=0; H_,W_=ids.shape
y=np.where(ok,V[F[np.clip(ids,0,None)]].mean(1)[...,1] if False else V[F[np.clip(ids,0,None)]].mean(2)[...,1],np.nan)
xs=CX-HX+(np.arange(W_)+.5)/PPM; zs=CZ+HZ-(np.arange(H_)+.5)/PPM; XX,ZZ=np.meshgrid(xs,zs)
def rel(sg): b=ndi.gaussian_filter(np.nan_to_num(y,nan=np.nanmean(y)),sg*PPM); return np.nan_to_num(y-b)
def poly(P):
    m=np.zeros((H_,W_),"u1"); P=np.array(P,float); cv2.fillPoly(m,[np.c_[(P[:,0]-CX+HX)*PPM,(CZ+HZ-P[:,1])*PPM].round().astype(np.int32)],1); return m>0
def big(m,k=1):
    lab,n=ndi.label(m); 
    if n==0: return m
    c=np.bincount(lab.ravel()); c[0]=0; keep=np.argsort(c)[::-1][:k]; return np.isin(lab,keep[c[keep]>0])
def smooth(m,s=.05,close=.15):
    m=ndi.binary_closing(m,np.ones((int(close*PPM),)*2,bool)); m=ndi.binary_fill_holes(m)
    d=ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m); return ndi.gaussian_filter(d/PPM,s*PPM)>0
d5=rel(.5); d8=rel(.3)
Z={ # loose zones (frame mm), traced on relief maps r_le.jpg / r_re.jpg
 "lashL":[(-3.8,1.55),(-3.6,2.25),(-2,2.9),(-1,3.4),(0,3.8),(1,3.95),(1.9,3.9),(2.55,3.3),(2.4,2.95),(1.8,2.88),(1,2.82),(0,2.62),(-1,2.32),(-2,1.97),(-3,1.62)],
 "whiteL":[(-3.2,1.75),(-2,2.25),(-1,2.75),(0,3.1),(1,3.25),(1.8,3.2),(2.3,3.0),(2.2,2.5),(1.5,2.0),(0.5,1.9),(-1,1.9),(-2.5,1.6)],
 "browL":[(-3.7,5.0),(-3.6,6.0),(-2,6.35),(0,6.4),(2,6.35),(3.9,5.95),(3.9,4.65),(2,4.6),(0,4.65),(-2,4.8),(-3,4.95)],
 "lashR":[(7.6,4.3),(7.8,4.9),(8.8,5.45),(9.8,5.95),(10.6,6.2),(11.3,6.1),(11.4,5.6),(10.8,5.45),(10,5.2),(9,4.75),(8.2,4.3)],
 "whiteR":[(8.0,4.35),(8.8,4.8),(9.8,5.25),(10.7,5.5),(11.1,5.2),(10.8,4.4),(10,3.95),(9,3.95),(8.3,4.05)],
 "browR":[(6.9,5.9),(7.1,6.8),(8,7.15),(9,7.6),(10,8.05),(10.9,8.5),(11.15,7.5),(10.6,7.15),(10,6.9),(9,6.5),(8,6.1)],
}
Zm={k:poly(v)&ok for k,v in Z.items()}
out={}
for s in "LR":
    lash=big(Zm["lash"+s]&(d5<0)); white=big(Zm["white"+s]&(d5>0)&~lash)
    lash=smooth(lash,.07,.12)&Zm["lash"+s]; white=smooth(white,.06,.12)&~lash
    brow=big(Zm["brow"+s]&(d8<-.0)); brow=ndi.binary_opening(brow,np.ones((int(.35*PPM),)*2,bool)); brow=smooth(big(brow),.14,.3)&smooth(Zm["brow"+s],.1,.1)
    cols=np.where(white.any(0))[0]; x0,x1=xs[cols[0]],xs[cols[-1]]; Wd=x1-x0
    rows=np.where(white.any(1))[0]; cz=(zs[rows[0]]+zs[rows[-1]])/2; cxm=(x0+x1)/2
    ir=(((XX-cxm)/(.225*Wd))**2+((ZZ-cz)/(.225*Wd))**2<=1)&white
    out.update({"lash"+s:lash,"white"+s:white,"iris"+s:ir,"brow"+s:brow}); print(s,"eye W %.2f"%Wd,{k:round(v.sum()/PPM**2,2) for k,v in out.items() if k.endswith(s)})
np.savez_compressed(sys.argv[1],xs=xs,zs=zs,PPM=PPM,**out)
t=np.clip(d5/.12,-1,1); im=np.stack([235*(1-np.abs(t))+255*np.clip(-t,0,1)*0,235*(1-np.abs(t)),235*(1-np.abs(t))],-1)
g=np.clip(128+60*(-t),0,255); im=np.stack([g,g,g],-1).astype(np.uint8)
for k,c in (("white",(80,200,80)),("iris",(200,60,200)),("lash",(220,40,40)),("brow",(40,90,230))):
    for s in "LR":
        m=out[k+s]; e=m^ndi.binary_erosion(m,iterations=2); im[e]=c
for k,v in Z.items():
    P=np.array(v); cv2.polylines(im,[np.c_[(P[:,0]-CX+HX)*PPM,(CZ+HZ-P[:,1])*PPM].round().astype(np.int32)],True,(255,200,0),1)
for gx in np.arange(-4,12.01,1): p=int((gx-CX+HX)*PPM); cv2.line(im,(p,0),(p,H_),(0,140,0),1); cv2.putText(im,f"{gx:.0f}",(p+2,14),0,.5,(0,0,200),1)
for gz in np.arange(-1,9.01,1): p=int((CZ+HZ-gz)*PPM); cv2.line(im,(0,p),(W_,p),(0,140,0),1); cv2.putText(im,f"{gz:.0f}",(2,p-2),0,.5,(0,0,200),1)
cv2.imwrite(sys.argv[2],im[...,::-1],[1,90])
