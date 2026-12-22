import sys; sys.path.insert(0,'..')
import numpy as np, r6, hmap, s_brows as SB, cv2
from scipy import ndimage as ndi
d0 = r6.load(r6.IN/'bride.npz'); d = r6.load('brows/bride.npz'); spec = SB.BROWS['bride_R']; part, c, rb, half = spec
V,F,L = d0['v'],d0['f'],d0['l']; cen=V[F].mean(1); N,ar=r6.normals(V,F)
near = r6.ball(V,F,c,rb,cen)&(L==1); n=(N[near]*ar[near,None]).sum(0); n/=np.linalg.norm(n)
sel = r6.ball(V,F,c,half*2.2,cen); pr = hmap.Proj(V,F,c,n,[0,0,1],half,SB.PPM,sel)
ids=pr.ids; ok=ids>=0; fid=np.maximum(ids,0); Lim=np.where(ok,L[fid],-1)
fixed=r6.design_fixed(V,F,d0['protect'],0.4,cen)
B,Mk,hair,seed0,info = SB.trace(pr,Lim,ok&near[fid],ok&fixed[fid],'x',None)
V2,F2,L2=d['v'],d['f'],d['l']; sel2=r6.ball(V2,F2,c,half*2.2)
pr2 = hmap.Proj(V2,F2,c,n,[0,0,1],half,SB.PPM,sel2); ok2=pr2.ids>=0; Lim2=np.where(ok2,L2[np.maximum(pr2.ids,0)],-1)
img = np.zeros(Lim2.shape+(3,),np.uint8); img[Lim2==0]=(170,190,230); img[Lim2==1]=(20,20,20); img[Lim2==2]=(255,255,255)
hmap.contour(img,B,(0,0,255)); cv2.imwrite('dbg_brow2.png', img[100:400, 0:600])
