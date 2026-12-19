"""local RELIEF of her face (frame depth minus a gaussian of it): blue = proud (ridges, lash beads, brow pads), red = recessed
(eye opening, creases).  relief.py OUT x,z,half[,sigma_mm=0.6[,range_mm=0.15]]  -> picture with a 0.5 mm grid, 120 px/mm"""
import sys,numpy as np,cv2; from scipy import ndimage as ndi; from common import *; from heads import fr; from qa_az import render as RD
o,M=fr("her"); z=np.load(J+"/intake/mesh.npz"); V=(z["v"].astype(float)-o)@M.T; F=z["f"].astype(np.int64)
a=list(map(float,sys.argv[2].split(",")))+[.6,.15]; x,q,h,sg,rg=a[:5]; P=120
ids,_=RD.ortho(RD.EmbreeIds(V,F),None,RD.view_dir(0,0),np.array([x,0,q]),h,h,P); ok=ids>=0
y=np.where(ok,V[F[np.clip(ids,0,None)]].mean(2)[...,1],np.nan); b=ndi.gaussian_filter(np.nan_to_num(y,nan=np.nanmean(y)),sg*P); d=y-b
t=np.clip(np.nan_to_num(d)/rg,-1,1); im=np.zeros(d.shape+(3,),np.uint8); im[...,2]=(255*np.clip(t,0,1)).astype(np.uint8)+((1-np.abs(t))*235).astype(np.uint8)
im[...,0]=(255*np.clip(-t,0,1)).astype(np.uint8)+((1-np.abs(t))*235).astype(np.uint8); im[...,1]=((1-np.abs(t))*235).astype(np.uint8); im[~ok]=40
n=im.shape[1]
for g in np.arange(np.ceil((x-h)*2)/2,x+h,.5):
    p=int((g-x+h)*P); cv2.line(im,(p,0),(p,n),(0,0,0) if g%1==0 else (120,120,120),1); g%1==0 and cv2.putText(im,f"{g:.0f}",(p+2,14),0,.5,(0,0,0),1)
for g in np.arange(np.ceil((q-h)*2)/2,q+h,.5):
    p=int((q+h-g)*P); cv2.line(im,(0,p),(n,p),(0,0,0) if g%1==0 else (120,120,120),1); g%1==0 and cv2.putText(im,f"{g:.0f}",(2,p-2),0,.5,(0,0,0),1)
cv2.imwrite(sys.argv[1],im[...,::-1] if False else im,[1,90])
