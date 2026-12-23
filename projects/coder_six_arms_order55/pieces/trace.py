"""trace.py : the logos of the four held things, straightened out of the customer-approved picture and split into flat spool colours (masks at PPM pixels per mm) -> trace.npz + trace.jpg"""
import json, cv2, numpy as np
from PIL import Image
J='projects/coder_six_arms_order55/'; im=np.asarray(Image.open(J+'art/full_v4_4k.png').convert('RGB')); S=2.6214; FR=json.load(open(J+'pieces/frames.json')); PPM=30
B={'console':((120,262,400,455),16.4),'tile':((858,262,1062,448),-15.2),'tablet':((50,470,350,740),11.0),'bag':((880,482,1135,752),-9.0)}
PAL={'black':(20,20,20),'white':(250,250,250),'red':(225,25,30),'red2':(250,70,70),'yellow':(255,235,5),'green':(8,125,60),'lime':(45,225,80),'blue':(0,190,250),'blue2':(5,145,250),'grey':(62,62,66),'skin':(255,170,115),'skin2':(225,130,80),'bg':(254,254,254)}
MAIN={'console':('black','red2','red','blue','grey'),'tile':('green',),'tablet':('black','grey'),'bag':('red',)}
def lab(a): return cv2.cvtColor((np.asarray(a,np.float32)/255).reshape(-1,1,3),cv2.COLOR_RGB2LAB).reshape(-1,3)
out={}; show=[]
for k,(b,ang) in B.items():
    x0,y0,x1,y1=[int(v*S) for v in b]; c=im[y0:y1,x0:x1]; h,w=c.shape[:2]; M=cv2.getRotationMatrix2D((w/2,h/2),-ang,1); r=cv2.warpAffine(c,M,(w,h),flags=cv2.INTER_CUBIC,borderValue=(255,255,255))
    n=list(PAL); d=((lab(cv2.bilateralFilter(r,7,30,5))[:,None]-lab([PAL[i] for i in n])[None])**2).sum(2).argmin(1).reshape(h,w); obj=np.isin(d,[n.index(i) for i in MAIN[k]]).astype(np.uint8); obj=cv2.morphologyEx(obj,cv2.MORPH_OPEN,np.ones((9,9),np.uint8))
    nc,lb,st,_=cv2.connectedComponentsWithStats(obj); big=np.isin(lb,[i for i in range(1,nc) if st[i,4]>.03*obj.sum()]); ys,xs=np.nonzero(big); bx=[np.percentile(xs,.05),np.percentile(ys,.05),np.percentile(xs,99.95),np.percentile(ys,99.95)]
    W,H=FR[k]['w'],FR[k]['h']; sx,sy=(bx[2]-bx[0])/W,(bx[3]-bx[1])/H; print(k,'px per mm',round(sx,2),round(sy,2),'picture w/h',round((bx[2]-bx[0])/(bx[3]-bx[1]),3),'block w/h',round(W/H,3))
    A=np.float32([[bx[0],bx[1]],[bx[2],bx[1]],[bx[0],bx[3]]]); D=np.float32([[0,0],[W*PPM,0],[0,H*PPM]]); q=cv2.warpAffine(r,cv2.getAffineTransform(A,D),(int(W*PPM),int(H*PPM)),flags=cv2.INTER_CUBIC,borderValue=(255,255,255)); out[k]=q
    v=cv2.resize(q,None,fx=700/max(q.shape),fy=700/max(q.shape)); s=np.full((700,700,3),255,np.uint8); s[:v.shape[0],:v.shape[1]]=v
    for i in range(0,int(max(W,H))+1,5): p=int(i*PPM*700/max(q.shape)); cv2.line(s,(p,0),(p,12),(255,0,255),2); cv2.line(s,(0,p),(12,p),(255,0,255),2)
    show.append(s)
np.savez_compressed(J+'pieces/trace.npz',**out); Image.fromarray(np.vstack([np.hstack(show[:2]),np.hstack(show[2:])])).save(J+'pieces/trace.jpg',quality=93)
