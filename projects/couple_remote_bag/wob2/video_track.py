import cv2,numpy as np
import sys; VID=sys.argv[1] if len(sys.argv)>1 else 's.mp4'; c=cv2.VideoCapture(VID); fps=c.get(5); ok,f=c.read(); print(f.shape,fps)
h,w=f.shape[:2]; s=h/454.   # overview tiles were 255 x 454 (w x h)
g0=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
P0=[(112,135),(108,185)]; T=int(26*s); R=[]  # crown edge, eyes
tm=[g0[int(y*s)-T:int(y*s)+T,int(x*s)-int(1.5*T):int(x*s)+int(1.5*T)] for x,y in P0]
k=0
while True:
    g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY); r=[]
    hsv=cv2.cvtColor(f,cv2.COLOR_BGR2HSV); m=((hsv[...,0]>4)&(hsv[...,0]<24)&(hsv[...,1]>45)&(hsv[...,2]>110)).astype(np.uint8); 
    for t,(x,y) in zip(tm,P0):
        x0,x1=max(0,int((x-95)*s)),min(w,int((x+95)*s)); y0,y1=max(0,int((y-60)*s)),int((y+75)*s); q=cv2.matchTemplate(g[y0:y1,x0:x1],t,cv2.TM_CCOEFF_NORMED); _,v,_,l=cv2.minMaxLoc(q); r+=[x0+l[0]+t.shape[1]/2,y0+l[1]+t.shape[0]/2,v]
    # crown: bright flat top face = brightest skin area in the top part
    b=m.copy(); b[int(250*s):]=0; n,lab,st,ct=cv2.connectedComponentsWithStats(b); i=1+st[1:,4].argmax() if n>1 else 0; ys,xs=np.nonzero(lab==i); top=ys<ys.min()+30*s; r+=[xs[top].mean(),ys.min(),len(xs)]
    R.append(r); ok,f=c.read()
    if not ok: break
R=np.array(R); np.save('r.npy',R); print(R.shape, s)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as p; t=np.arange(len(R))/fps
fig,a=p.subplots(3,1,figsize=(18,10)); a[0].plot(t,R[:,0],label='crown x tmpl'); a[0].plot(t,R[:,3],label='eyes x'); a[0].plot(t,R[:,6],label='skin top x'); a[0].legend(); a[1].plot(t,R[:,2]); a[1].plot(t,R[:,5]); a[2].plot(t,R[:,8]); [x.set_xticks(np.arange(0,19.5,.5)) or x.grid() for x in a]; p.tight_layout(); p.savefig('plot.png',dpi=70)
