import numpy as np, cv2
im=cv2.imread('projects/studio_wall/w/photo_local.jpg').astype(np.float32); H,W=im.shape[:2]
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); hole=np.zeros((H,W),np.uint8)
cv2.fillPoly(hole,[np.array([(645,268),(1010,272),(1012,290),(1295,292),(1322,752),(1052,784),(1040,782),(985,790),(722,822)],np.int32)],1)
near=np.zeros((H,W),np.uint8); cv2.fillPoly(near,[np.array([(330,0),(1570,0),(1590,650),(1340,660),(1325,900),(900,880),(840,900),(640,850),(600,700),(420,700)],np.int32)],1)
g=(near>0)&(hole==0)&(im.min(2)>140); u,v=xx/W,yy/H
B=lambda m: np.stack([u[m]**i*v[m]**j for i in range(5) for j in range(5-i)],1)
out=im.copy(); m=hole>0; rng=np.random.default_rng(1)
idx=np.flatnonzero(g.ravel()); s=np.zeros(g.size,bool); s[rng.choice(idx,60000,replace=False)]=1; s=s.reshape(g.shape)
A=B(s); fit=np.zeros_like(im)
for c in range(3):
    k=np.linalg.lstsq(A,im[...,c][s],rcond=None)[0]; r=im[...,c][s]-A@k; ok=np.abs(r)<12; k=np.linalg.lstsq(A[ok],im[...,c][s][ok],rcond=None)[0]; print(c,'fit rms',np.std(r[ok]).round(2)); fit[...,c][m]=B(m)@k
bl=cv2.GaussianBlur(im,(0,0),6); tex=(im-bl)[20:20+230,700:700+600]; T=np.tile(np.vstack([np.hstack([tex,tex[:,::-1]]),np.hstack([tex[::-1],tex[::-1,::-1]])]),(5,3,1))[:H,:W]
a=cv2.GaussianBlur(cv2.dilate(hole,np.ones((5,5))).astype(np.float32),(0,0),4)[...,None]
f2=im.copy(); d=cv2.dilate(hole,np.ones((25,25)))>0; 
for c in range(3): f2[...,c][d]=B(d)@np.linalg.lstsq(A,im[...,c][s],rcond=None)[0]
out=im*(1-a)+(f2+np.where(d[...,None],T,0))*a
cv2.imwrite('projects/studio_wall/w/clean.png',out.clip(0,255).astype(np.uint8)); cv2.imwrite('projects/studio_wall/w/clean_s.jpg',cv2.resize(out.clip(0,255).astype(np.uint8),(1106,830)))
