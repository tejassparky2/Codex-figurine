"""bigger_head.py SCALE : the customer's picture with the man's head SCALE x bigger (sharp head taken from the man-alone picture, cut under the beard) + a short video of the wobble.
Out: renders/Bobblehead-preview.png, renders/Bobblehead-wobble.mp4 (pivot = top of the neck, damped swing; a preview, not a measurement)."""
import cv2,numpy as np,sys,subprocess,math
S=float(sys.argv[1]) if len(sys.argv)>1 else 1.3
W=cv2.imread('art/suv_whole_flat1.png').astype(np.float32); M=cv2.imread('art/suv_man_front1.png').astype(np.float32)
# head of M: outside = not white, underneath = lower edge of the beard
g=M[:440]; mn=g.min(2); nw=(mn<244).astype(np.uint8); n,l,st,_=cv2.connectedComponentsWithStats(nw); m=(l==1+np.argmax(st[1:,4])); dark=g.max(2)<82
low=np.full(M.shape[1],-1.)
for x in range(391,616):
    d=np.where(dark[:,x])[0]
    if len(d): low[x]=d[-1]
xs=np.arange(391,616); ok=low[391:616]>300; low[391:616]=cv2.GaussianBlur(np.interp(xs,xs[ok],low[391:616][ok]).astype(np.float32).reshape(1,-1),(0,0),2.5)[0]
yy,xx=np.mgrid[0:440,0:M.shape[1]].astype(np.float32); lim=np.where((xx>=391)&(xx<616),low[None,:],318.)
a=np.clip((250-mn)/14,0,1)*cv2.dilate(m.astype(np.uint8),np.ones((3,3)))*np.clip(lim+1-yy,0,1); a[mn<236]=np.minimum(1,np.clip(lim+1-yy,0,1))[mn<236]*m[mn<236]
fill=np.zeros_like(m,np.uint8); c,_=cv2.findContours((a>0.5).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cv2.drawContours(fill,[max(c,key=cv2.contourArea)],-1,1,-1); er=cv2.erode(fill,np.ones((3,3))); a[er>0]=1; a*=cv2.dilate(fill,np.ones((3,3)))
a=np.clip((cv2.GaussianBlur(a.astype(np.float32),(0,0),1.3)-0.5)*1.6+0.42,0,1); px=503.; py=float(low[480:526].max()); f=S*178/286; print('beard bottom M',py,'scale',round(f,3),'head',round(286*f),'x',round((py-11)*f),'px')
# picture without a head: white, plus a neck up into the head
B=W.copy(); B[:484]=np.where((np.arange(1024)[None,:,None]>380)&(np.arange(1024)[None,:,None]<610),254,B[:484]); nk=np.median(W[506:512,480:512].reshape(-1,3),0)
hh=cv2.GaussianBlur(((yy*0+1)),(0,0),1) # keep the shape helper simple
neck=np.zeros((1536,1024),np.float32); cv2.rectangle(neck,(447,440),(547,500),1,-1); keep=(np.mgrid[0:1536,0:1024][0]<=500); dkold=((W.max(2)<90)&(np.mgrid[0:1536,0:1024][0]>478)&(np.mgrid[0:1536,0:1024][0]<515)&(np.abs(np.mgrid[0:1536,0:1024][1]-496)<80)).astype(np.uint8)
sh=(0.80+0.20*np.cos(np.clip((np.arange(1024)-497)/56.,-1,1)*math.pi/2))[None,:,None]; NK=nk*sh; area=np.maximum(neck*keep,cv2.dilate(dkold,np.ones((7,7))).astype(np.float32)*(np.abs(np.arange(1024)-497)<54)[None,:]); area=cv2.GaussianBlur(area,(0,0),0.8)[...,None]; B=B*(1-area)+NK*area
TX,TY=497.,506.; PIV=(TX,TY-22)
def frame(deg,dx=0.,dy=0.):
    A=np.array([[f,0,TX-px*f+dx],[0,f,TY-py*f+dy]],np.float64); r=math.radians(deg); c,s=math.cos(r),math.sin(r); R=np.array([[c,-s,PIV[0]-c*PIV[0]+s*PIV[1]],[s,c,PIV[1]-s*PIV[0]-c*PIV[1]]]); Q=R@np.vstack([A,[0,0,1]])
    H=cv2.warpAffine(g*a[...,None],Q,(1024,1536),flags=cv2.INTER_AREA if f<1 else cv2.INTER_CUBIC); al=np.clip(cv2.warpAffine(a,Q,(1024,1536),flags=cv2.INTER_AREA),0,1)[...,None]
    s2=cv2.GaussianBlur(cv2.warpAffine(a,Q+np.array([[0,0,0],[0,0,9.]]),(1024,1536)),(0,0),7)[...,None]*(np.mgrid[0:1536,0:1024][0]>470)[...,None]*0.30; base=B*(1-s2*(B.min(2,keepdims=True)<250)); return np.clip(base*(1-al)+H,0,255).astype(np.uint8)
OUT=next((x[6:] for x in sys.argv if x.startswith('--out=')),'renders/Bobblehead-preview.png'); P=frame(0); cv2.imwrite(OUT,P); cv2.imwrite('art/look_prev.jpg',np.hstack([P[130:620,250:760],frame(9)[130:620,250:760],frame(-9)[130:620,250:760]]),[1,93])
if '--video' in sys.argv:
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s','720x1080','-r','30','-i','-','-c:v','libx264','-pix_fmt','yuv420p','-crf','18','-movflags','+faststart','renders/Bobblehead-wobble.mp4'],stdin=subprocess.PIPE)
    for k in range(150):
        t=k/30.; u=max(0,t-0.5); amp=10*math.exp(-0.75*u)*(1 if u>0 else 0)*min(1,(150-k)/20); d=amp*math.sin(2*math.pi*2.6*u); p.stdin.write(cv2.resize(frame(d,0,1.2*amp/10*math.sin(2*math.pi*5.2*u)),(720,1080),interpolation=cv2.INTER_AREA).tobytes())
    p.stdin.close(); print('video',p.wait())
