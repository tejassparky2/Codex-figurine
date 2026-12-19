"""depth (frame y) map of her eye area at 120 px/mm with 0.5 mm grid: eyeball recess vs lid ridges.  eyedepth.py OUT x,z,half"""
import sys,numpy as np,cv2; from common import *; from heads import fr; from qa_az import render as RD
o,M=fr("her"); z=np.load(J+"/intake/mesh.npz"); V=(z["v"].astype(float)-o)@M.T; F=z["f"].astype(np.int64)
x,q,h=map(float,sys.argv[2].split(",")); P=120
ids,_=RD.ortho(RD.EmbreeIds(V,F),None,RD.view_dir(0,0),np.array([x,0,q]),h,h,P); ok=ids>=0
y=np.where(ok,V[F[np.clip(ids,0,None)]].mean(2)[...,1],np.nan)
from scipy import ndimage as ndi
base=ndi.gaussian_filter(np.nan_to_num(y,nan=np.nanmean(y)),.6*P); d=y-base   # + = deeper than surroundings
im=np.clip((d+.25)/.5,0,1); im=cv2.applyColorMap((im*255).astype(np.uint8),cv2.COLORMAP_JET)
n=im.shape[0]
for t in np.arange(np.ceil((x-h)*2)/2,x+h,.5):
    p=int((t-x+h)*P); cv2.line(im,(p,0),(p,n),(255,255,255),1 if t%1 else 2); cv2.putText(im,f"{t:g}",(p+2,14),0,.45,(255,255,255),1)
for t in np.arange(np.ceil((q-h)*2)/2,q+h,.5):
    p=int((q+h-t)*P); cv2.line(im,(0,p),(n,p),(255,255,255),1 if t%1 else 2); cv2.putText(im,f"{t:g}",(2,p-2),0,.45,(255,255,255),1)
cv2.imwrite(sys.argv[1],im); np.save(sys.argv[1]+".npy",d)
