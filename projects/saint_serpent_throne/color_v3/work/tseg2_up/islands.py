"""Layers that would start in the air (islands) and worst unsupported reach, by slicing the mesh at 0.16 mm on a 0.1 mm grid.
usage: islands.py PART.npz [x0 x1 y0 y1 z0 z1 name]...   prints islands on outer faces and per box the largest reach beyond the layer below."""
import sys,numpy as np
from scipy import ndimage as nd
from PIL import Image,ImageDraw
z=np.load(sys.argv[1]);V,F=z['v'].astype(float),z['f'].astype(int); lo=V.min(0);g=.1;W,H=[int(np.ceil((V[:,i].max()-lo[i])/g))+8 for i in(0,1)]
T=V[F];zl,zh=T[:,:,2].min(1),T[:,:,2].max(1); order=np.argsort(zl)
boxes=[(*map(float,sys.argv[i:i+6]),sys.argv[i+6]) for i in range(2,len(sys.argv),7)]; best={b[6]:(0,0) for b in boxes}; hist={b[6]:[] for b in boxes}
prev=None; h=.16; nz=int((V[:,2].max()-lo[2])/h); out=[]
for k in range(nz):
    zc=lo[2]+h*(k+.5); m=np.flatnonzero((zl<=zc)&(zh>zc)); t=T[m]; s=t[:,:,2]>zc
    # parity fill: each crossing segment flips all pixels to its right, row by row
    pts=[]
    for a,b in((0,1),(1,2),(2,0)):
        c=s[:,a]!=s[:,b]; u=(zc-t[:,a,2])/np.where(c,t[:,b,2]-t[:,a,2],1); p=t[:,a,:2]+u[:,None]*(t[:,b,:2]-t[:,a,:2]); pts.append(np.where(c[:,None],p,np.nan))
    P=np.stack(pts,1); ok=~np.isnan(P[:,:,0]); ix=np.argsort(~ok,axis=1,kind='stable')[:,:2]; S=np.take_along_axis(P,ix[:,:,None],1); S=(S-lo[:2])/g+4
    x0,y0,x1,y1=S[:,0,0],S[:,0,1],S[:,1,0],S[:,1,1]; sw=y0>y1; x0,x1=np.where(sw,x1,x0),np.where(sw,x0,x1); y0,y1=np.where(sw,y1,y0),np.where(sw,y0,y1)
    r0=np.ceil(y0-.5).astype(int); r1=np.ceil(y1-.5).astype(int); n=np.maximum(r1-r0,0); i=np.repeat(np.arange(len(n)),n); r=np.concatenate([np.arange(a,b) for a,b in zip(r0[n>0],r1[n>0])]) if n.any() else np.zeros(0,int)
    xc=x0[i]+(r+.5-y0[i])/(y1[i]-y0[i])*(x1[i]-x0[i]); D=np.zeros((H+1,W+1),np.int32); np.add.at(D,(np.clip(r,0,H),np.clip(np.ceil(xc-.5).astype(int),0,W)),1); A=(np.cumsum(D,1)%2==1)[:H,:W]
    if prev is not None:
        lab,q=nd.label(A); 
        if q:
            su=nd.maximum(prev,lab,np.arange(1,q+1)); ar=np.bincount(lab.ravel())[1:]
            for j in np.flatnonzero((su==0)&(ar>4)):
                c=nd.center_of_mass(lab==j+1); out.append((round((c[1]-4)*g+lo[0],1),round((c[0]-4)*g+lo[1],1),round(zc,1),round(ar[j]*g*g,2)))
        d=None
        for b in boxes:
            if b[4]<=zc<=b[5]:
                if d is None: d=nd.distance_transform_edt(~prev)*g
                a0,a1=[int((b[i]-lo[0])/g)+4 for i in(0,1)]; c0,c1=[int((b[i]-lo[1])/g)+4 for i in(2,3)]; sub=(d*A)[max(c0,0):c1,max(a0,0):a1]; v=float(sub.max()) if sub.size else 0; hist[b[6]].append(v)
                if v>best[b[6]][0]: best[b[6]]=(round(v,2),round(zc,1))
    prev=A
print('islands (x,y,z,mm2):',out)
for b in boxes:
    q=np.array(hist[b[6]]); print(b[6],'worst reach %.2f mm at z %.1f; layers > 0.2 mm: %d, > 0.4 mm: %d'%(*best[b[6]],(q>.2).sum(),(q>.4).sum()))
