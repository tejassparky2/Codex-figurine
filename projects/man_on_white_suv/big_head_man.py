"""big_head_man.py [SCALE=1.6] : the man alone, FRONT and BACK, with the head SCALE x bigger on the same body -> art/man_big_front.png, art/man_big_back.png (Tripo input), renders/Man-big-head-front-back.jpg.
The head is cut under the beard (front) / under the hair (back) and grows round the beard's lowest point; the neck is filled up behind it."""
import cv2,numpy as np,sys
S=float(sys.argv[1]) if len(sys.argv)>1 else 1.6; UP=300; PX,PY=503.,414.
def one(side):
    g=cv2.imread(f'art/suv_man_{side}1.png').astype(np.float32); H,W=g.shape[:2]; mn=g.min(2); mx=g.max(2); T=440
    n,l,st,_=cv2.connectedComponentsWithStats((mn<244).astype(np.uint8)); fig=l==1+np.argmax(st[1:,4])
    dark=(mx<82)&fig; dark[T:]=0; cols=np.where(dark[:T].any(0))[0]; x0,x1=cols.min(),cols.max(); low=np.full(W,-1.)
    for x in range(x0,x1+1):
        d=np.where(dark[:,x])[0]
        if len(d): low[x]=d[-1]
    free=345. if side=='front' else 432.
    if side=='back':
        for x in range(x0,x1+1):                      # beside the hair: beard + cheek belong to the head down to the beard's end
            if low[x]<345 or low[x]>380: low[x]=432.
    low[low<(300 if side=='front' else 345)]=free      # ear columns: everything above the shirt
    if side=='front': low[391:616]=cv2.GaussianBlur(low[391:616].reshape(1,-1).astype(np.float32),(0,0),2.5)[0]
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32); lim=np.where((xx>=x0)&(xx<=x1),low[None,:],free)      # outside the hair: the ears
    a=(fig&(yy<=lim)&(yy<T)).astype(np.uint8); n,l,st,_=cv2.connectedComponentsWithStats(a); a=(l==1+np.argmax(st[1:,4])).astype(np.uint8)
    c,_=cv2.findContours(a,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); f=np.zeros_like(a); cv2.drawContours(f,[max(c,key=cv2.contourArea)],-1,1,-1); a=f
    # body without a head, neck pulled up behind it
    B=np.full((H+UP,W,3),254,np.float32); b=g.copy(); hd=cv2.dilate(a,np.ones((9,9))); hd|=cv2.dilate((dark&(yy>330)).astype(np.uint8),np.ones((11,11))); hd[:350]|=(fig[:350]).astype(np.uint8); b[hd>0]=254
    if side=='front': kp=(yy>lim-1)&(yy>380)&(np.abs(xx-PX)<90); b[kp]=g[kp]      # the old neck under the beard stays as it was
    B[UP:]=b
    if side=='back':                                  # jaw + neck between the big head and the collar: wide under the hair, as wide as before at the collar
        ns=np.median(g[395:425,470:540].reshape(-1,3),0); y0,y1=PY+UP-(PY-372)*S,741.; yy2,xx2=np.mgrid[0:H+UP,0:W].astype(np.float32); u=np.clip((yy2-y0)/(y1-y0),0,1); cx=508.; hw=85+60*(1-u**2.2)
        n_=np.clip(hw-np.abs(xx2-cx)+.5,0,1)*(yy2>y0-75)*np.clip((y1-yy2)/3.,0,1); s_=.80+.20*np.cos(np.clip((xx2-cx)/hw,-1,1)*np.pi/2)-.10*np.exp(-np.clip(yy2-y0,0,None)/14.); n_=cv2.GaussianBlur(n_.astype(np.float32),(0,0),1.)[...,None]; n_=n_*(1-np.clip((yy2-(UP+436))/4.,0,1)[...,None]*(np.pad(mn,((UP,0),(0,0)),constant_values=255)>215)[...,None]); B=B*(1-n_)+ns*s_[...,None]*n_
    A=np.array([[S,0,PX-PX*S],[0,S,PY+UP-PY*S]]); src=g.copy(); inn=cv2.erode(a,np.ones((5,5))); d,lab=cv2.distanceTransformWithLabels(1-inn,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); idx=np.zeros((lab.max()+1,2),int); iy,ix=np.where(inn>0); idx[lab[iy,ix]]=np.stack([iy,ix],1); q=idx[lab]; src=g[q[...,0],q[...,1]]      # rim pixels take the colour from inside: no light fringe
    h=cv2.warpAffine(src,A,(W,H+UP),flags=cv2.INTER_CUBIC); m=np.clip((cv2.GaussianBlur(cv2.warpAffine(a.astype(np.float32),A,(W,H+UP),flags=cv2.INTER_LINEAR),(0,0),3.2)-.5)*3.2+.36,0,1)[...,None]
    o=np.clip(B*(1-m)+h*m,0,255).astype(np.uint8); cv2.imwrite(f'art/man_big_{side}.png',o); print(side,'head box',cv2.boundingRect(a)); return o
f,b=one('front'),one('back'); s=np.hstack([f,b]); cv2.imwrite('renders/Man-big-head-front-back.jpg',s,[1,93]); print(s.shape)
