"""mouth_sec.py MESH OUT.jpg : side sections of the mouth (y forward-back, z up) at several x, coloured by label; prints teeth numbers"""
import sys; sys.path[:0]=['scripts']; import numpy as np, npz_store; from PIL import Image, ImageDraw
z=np.load(sys.argv[1]); V,F,L=z['v'].astype(float),z['f'],z['l'].astype(int); col={0:(222,150,120),1:(0,0,0),2:(40,120,255)}; X=[-9,-8,-7,-6,-5,-4,-3,-2,-1,0,1,2,3,4,5,6,7,8,9]; W,H=360,420; y0,z0,k=-20,98.5,33
b=(np.abs(V[F][:,:,0]).max(1)<12)&(V[F][:,:,2].min(1)>97)&(V[F][:,:,2].max(1)<112); T,l=V[F[b]],L[b]; o=Image.new('RGB',(W*7,H*3),'white'); d=ImageDraw.Draw(o)
for i,x in enumerate(X):
    ox,oy=i%7*W,i//7*H; s=T[:,:,0]-x; m=np.flatnonzero((s.min(1)<0)&(s.max(1)>0)); d.text((ox+5,oy+3),f'x {x}',fill='red')
    for t in m:
        q=[]
        for a,c in ((0,1),(1,2),(2,0)):
            if s[t,a]*s[t,c]<0: f=s[t,a]/(s[t,a]-s[t,c]); q.append(T[t,a]+f*(T[t,c]-T[t,a]))
        if len(q)==2: p=[(ox+(u[1]-y0)*k,oy+H-(u[2]-z0)*k) for u in q]; d.line(p,fill=col.get(l[t],(0,160,0)),width=3)
    for g in range(0,12): d.text((ox+g*k*1,oy+H-12),str(y0+g) if g%2==0 else '',fill='gray'); d.text((ox+W-26,oy+H-g*k-6),f'{z0+g:.0f}' if g%2 else '',fill='gray')
o.save(sys.argv[2],quality=90); w=(l==2); C=T.mean(1)[w]; print('white faces box',C.min(0).round(2),C.max(0).round(2))
