"""v6 -> final: 6.4 heads tall (body rows stretched, heads untouched), the tiny light dots in the irises painted out, white background really white."""
import cv2, numpy as np
from scipy import ndimage as ndi
a=cv2.imread('projects/school_couple/renders/v6.png'); H,W=a.shape[:2]; g=a.max(2)
n=0
for x0,y0,x1,y1 in((345,155,505,365),(555,240,695,425)):
    s=g[y0:y1,x0:x1]; dark=s<75; hole=ndi.binary_fill_holes(dark)&~dark; l,c=ndi.label(hole)
    for k in range(1,c+1):
        m=l==k
        cy,cx=np.argwhere(m).mean(0)+(y0,x0)
        if m.sum()<40 and min(np.hypot(cx-ex,cy-ey) for ex,ey in((407,276),(456,276),(589,340),(633,336)))<9: a[y0:y1,x0:x1][ndi.binary_dilation(m,iterations=1)]=(24,22,22); n+=1
print('light dots painted out',n)
y0,y1,f=430,1175,1.15; mid=cv2.resize(a[y0:y1],(W,int((y1-y0)*f)),interpolation=cv2.INTER_CUBIC); b=np.vstack([a[:y0],mid,a[y1:]])
v=b.min(2).astype(float); neutral=(b.max(2)-b.min(2)<8)&(v>215); k=np.clip((v-225)/25,0,1)[...,None]*neutral[...,None]; b=(b*(1-k)+np.clip(b*(255/250.),0,255)*k).astype(np.uint8); b[(b.min(2)>=250)]=255; b=b[90:]; print(b.shape)
cv2.imwrite('projects/school_couple/School-couple-figurine-render.jpg',b,[cv2.IMWRITE_JPEG_QUALITY,95])
w=np.where((b.min(2)<200).any(1))[0]; print('figure rows',w.min(),w.max())
z=cv2.resize(b[60:330,330:720],None,fx=2.4,fy=2.4,interpolation=cv2.INTER_CUBIC); t=cv2.resize(b,None,fx=.62,fy=.62,interpolation=cv2.INTER_AREA); h=max(z.shape[0],t.shape[0]); q=lambda i:np.vstack([i,np.full((h-i.shape[0],i.shape[1],3),200,np.uint8)]); cv2.imwrite('C:/Users/tejas/AppData/Local/Temp/claude/s/807956082965/scratchpad/sc3.jpg',np.hstack([q(t),q(z)]))
