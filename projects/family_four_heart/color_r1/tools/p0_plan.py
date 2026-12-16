"""rough colour-by-height table from the raw texture (before colouring): which colours meet at each height."""
import numpy as np, sys
R="C:/Users/tejas/Documents/figurines/"; sys.path.insert(0,R+"scripts")
from skimage.color import rgb2lab
z=np.load(R+"projects/family_four_heart/intake/mesh.npz"); v=z["v"].astype(float); f=z["f"]; rgb=z["rgb"]
c=v[f].mean(1); a=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2
P=dict(skin=[(226,130,55),(205,105,35),(180,90,30)],black=[(20,18,18),(45,40,40),(40,22,18)],white=[(235,232,225),(200,195,188)],brown=[(80,60,40),(60,45,25)],
 orange=[(240,110,20),(205,80,5)],red=[(200,45,20),(165,30,10)],blue=[(40,85,160)],beige=[(225,195,160),(200,165,130)],denim=[(165,185,215),(130,150,185)],grey=[(95,90,88),(75,72,70)],pink=[(230,35,100),(190,20,80)])
N=list(P); pr=[(i,q) for i,k in enumerate(N) for q in P[k]]
D=np.stack([np.linalg.norm(rgb2lab(rgb[f].mean(1)[None]/255.)[0]-rgb2lab(np.array(q)[None,None]/255.)[0,0],axis=1) for _,q in pr],1)
l=np.array([i for i,_ in pr])[D.argmin(1)]
x,y,h=c.T
g=lambda k:N.index(k)
def only(k,m,to):
    w=(l==g(k))&~m; l[w]=g(to)
only("pink",(x>25)&(h<14),"skin"); only("grey",(x<5)&(h<14),"black"); only("blue",(x<-22)&(h>78)&(h<104),"black"); only("orange",(x<-18)&(h>35)&(h<85),"skin")
only("red",((x>0)&(h>38)&(h<68)),"skin"); only("brown",(x>-35)&(x<18)&(h>50)&(h<105)&~((x>8)&(y>0)&(h>95)),"black"); only("denim",(x>25)&(h>28)&(h<45),"white"); only("beige",(x>0)&(x<28)&(h>45)&(h<95),"skin")
np.save(R+"projects/family_four_heart/color_r1/l0_rough.npy",l.astype(np.int16))
for t in (0,-45):
    s,co=np.sin(np.radians(t)),np.cos(np.radians(t)); H=s*v[:,1]+co*v[:,2] if t else v[:,2].copy(); H=H-H.min(); hh=H[f].mean(1)
    print("tilt",t,"height",H.max().round(1))
    for i,k in enumerate(N):
        m=l==i; o=np.argsort(hh[m]); cw=np.cumsum(a[m][o]); q=hh[m][o][np.searchsorted(cw,[.005*cw[-1],.995*cw[-1]])]; print("  %-7s %7.0f mm2  %6.1f - %6.1f"%(k,a[m].sum(),*q))
    for b in range(0,int(H.max()),6):
        m=(hh>=b)&(hh<b+6); r=np.bincount(l[m],a[m],len(N)); print("   %3d "%b,[N[i] for i in np.argsort(-r) if r[i]>4])
