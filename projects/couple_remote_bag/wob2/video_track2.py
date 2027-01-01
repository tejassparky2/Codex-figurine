import cv2,numpy as np
c=cv2.VideoCapture('ms.mp4'); fps=c.get(5); ok,f=c.read(); h,w=f.shape[:2]; s=h/404.; g0=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
def cut(x,y,a,b): return g0[int((y-b)*s):int((y+b)*s),int((x-a)*s):int((x+a)*s)].copy()
H=cut(115,190,38,34); N=cut(190,275,24,14); R=[]                                       # face, pliers joint
import math
while True:
    g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY); r=[]
    for t,(x,y),(dx,dy) in((H,(115,190),(50,45)),(N,(190,275),(30,40))):
        x0,y0=max(0,int((x-dx)*s-t.shape[1]/2)),max(0,int((y-dy)*s-t.shape[0]/2)); x1,y1=min(w,int((x+dx)*s+t.shape[1]/2)),min(h,int((y+dy)*s+t.shape[0]/2)); q=cv2.matchTemplate(g[y0:y1,x0:x1],t,cv2.TM_CCOEFF_NORMED); _,v,_,l=cv2.minMaxLoc(q)
        # sub pixel
        X,Y=l; 
        if 0<X<q.shape[1]-1: a,b,d=q[Y,X-1],q[Y,X],q[Y,X+1]; X=X+(a-d)/(2*(a-2*b+d)+1e-9)
        if 0<l[1]<q.shape[0]-1: a,b,d=q[l[1]-1,l[0]],q[l[1],l[0]],q[l[1]+1,l[0]]; Y=Y+(a-d)/(2*(a-2*b+d)+1e-9)
        r+=[x0+X+t.shape[1]/2,y0+Y+t.shape[0]/2,v]
    R.append(r); ok,f=c.read()
    if not ok: break
R=np.array(R); np.save('r2.npy',R); t=np.arange(len(R))/fps; print(fps,len(R),s)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as p
fig,a=p.subplots(3,1,figsize=(20,11)); a[0].plot(t,R[:,0]-R[:,3]); a[0].set_ylabel('face x - pliers'); a[1].plot(t,R[:,1]-R[:,4]); a[1].set_ylabel('face y'); a[2].plot(t,R[:,2]); a[2].plot(t,R[:,5]); [x.set_xticks(np.arange(0,25.5,.5)) is None or x.grid() for x in a]; p.tight_layout(); p.savefig('plot2.png',dpi=65)
