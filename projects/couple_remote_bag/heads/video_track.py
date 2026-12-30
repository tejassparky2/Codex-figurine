"""video_track.py : how far and how fast each head swings in the owner's video (templates followed against the base; run in the folder of the video v3.mp4)."""
import subprocess,numpy as np,cv2,sys
W,H=1080,1920; p=subprocess.Popen(['ffmpeg','-v','error','-hwaccel','cuda','-i','v3.mp4','-vf',f'scale={W}:{H}','-pix_fmt','gray','-f','rawvideo','-'],stdout=subprocess.PIPE,bufsize=10**8)
fr=[]; 
while True:
    b=p.stdout.read(W*H)
    if len(b)<W*H: break
    fr.append(np.frombuffer(b,np.uint8).reshape(H,W))
print(len(fr)); k0=480; cv2.imwrite('k0.png',fr[k0])
BX=dict(base=(148,1323,634,1395),him=(423,507,634,782),her=(85,655,275,930),pur=(803,1035,993,1268),plier=(815,1680,915,1800))
def find(f,T,cx,cy,r):
    h,w=T.shape; x0,y0=max(0,int(cx-r)),max(0,int(cy-r)); x1,y1=min(W,int(cx+w+r)),min(H,int(cy+h+r)); 
    if y1-y0<h+2 or x1-x0<w+2: return cx,cy,0
    m=cv2.matchTemplate(f[y0:y1,x0:x1],T,cv2.TM_CCOEFF_NORMED); _,s,_,(a,b)=cv2.minMaxLoc(m); dx=dy=0
    if 0<a<m.shape[1]-1: q=m[b,a-1:a+2]; dx=(q[0]-q[2])/(2*(q[0]-2*q[1]+q[2])+1e-9)
    if 0<b<m.shape[0]-1: q=m[b-1:b+2,a]; dy=(q[0]-q[2])/(2*(q[0]-2*q[1]+q[2])+1e-9)
    return x0+a+dx,y0+b+dy,s
T={k:fr[k0][y0:y1,x0:x1] for k,(x0,y0,x1,y1) in BX.items()}; O={k:np.full((len(fr),3),np.nan) for k in BX}
for rng in(range(k0,len(fr)),range(k0-1,-1,-1)):
    pos={k:np.array(BX[k][:2],float) for k in BX}
    for i in rng:
        for k in('base','plier'): x,y,s=find(fr[i],T[k],*pos[k],40); O[k][i]=x,y,s; pos[k]=np.array([x,y]) if s>.6 else pos[k]
        for k,ref in(('him','base'),('her','base'),('pur','plier')): c=np.array(BX[k][:2])+pos[ref]-np.array(BX[ref][:2]); x,y,s=find(fr[i],T[k],*c,75); O[k][i]=x,y,s
np.savez('v3.npz',**O)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
t=np.arange(len(fr))/60.; f,ax=plt.subplots(3,1,figsize=(19,11),sharex=True)
for a,(k,ref) in zip(ax,(('him','base'),('her','base'),('pur','plier'))): x=O[k][:,0]-O[ref][:,0]; x=np.where(O[k][:,2]>.55,x,np.nan); a.plot(t,x-np.nanmedian(x),lw=.8); a.plot(t,(O[k][:,2]-1)*30,'r',lw=.4); a.set_title(k); a.grid(); a.set_ylim(-60,60); a.set_xticks(range(0,30))
plt.tight_layout(); plt.savefig('v3.png',dpi=62)
