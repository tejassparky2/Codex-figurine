"""h2_smooth.py IN.npz OUT.npz : the seam and the last finger bumps of the new palms: skin points behind the piece slide onto a smoothed surface (closing 2.5 mm, gaussian 0.8 mm); fades out at the slot, the wrist and the front fingers.  Same triangles."""
import sys, numpy as np; sys.path[:0]=['projects/coder_six_arms_order55/ready/v5']; from h1_palms import *; from scipy.interpolate import RegularGridInterpolator as RG
z=np.load(sys.argv[1]); V,F,L=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int); man=mk(V,F); skin=np.ones(len(V),bool); skin[F[L!=0].ravel()]=False; U=V.copy()
for k,(x0,x1,y0) in list(HAND.items())+[('bag',HAND['bag'])]:
    man=mk(U,F) if k=='bag' else man; V=U.copy() if k=='bag' else V
    R,t=B.pose(k); t=t-[0,0,2.]; q=np.load(f'projects/coder_six_arms_order55/ready/p/{k}.npz')['v']; fl=-float(np.ptp(q[:,1]))/2-.45; zb=-.2 if k!='tile' else -.35; loc=man.translate(tuple(-t)).transform(np.c_[R.T,np.zeros(3)])
    X=np.arange(x0-9,x1+9,h); Y=np.arange(fl+y0-6,fl+8,h); Z=np.arange(-12,5,h); G=grid(loc,X,Y,Z); up=Y>fl; kz=int(np.argmin(abs(Z-(zb-.15)))); G[:,:,kz:]=np.where(up[None,:,None],G[:,:,kz-1][:,:,None],G[:,:,kz:])      # carried on over the slot: the edge at the piece stays
    r=2.5 if k!='bag' else 3.4; Q=np.pad(G,20,mode='edge'); C=ndi.distance_transform_edt(~Q)*h<=r; C=(ndi.distance_transform_edt(C)*h>r)[20:-20,20:-20,20:-20]|G; f=ndi.gaussian_filter(sd(C),(.8 if k!='bag' else 1.)/h); gr=np.gradient(f,h); I=RG((X,Y,Z),f,bounds_error=False,fill_value=np.nan); D=[RG((X,Y,Z),g_,bounds_error=False,fill_value=0) for g_ in gr]
    p=(V-t)@R; m=skin&(p[:,0]>X[2])&(p[:,0]<X[-3])&(p[:,1]>Y[2])&(p[:,1]<Y[-3])&(p[:,2]>Z[2])&(p[:,2]<2.8); i=np.flatnonzero(m); a=p[i].copy()
    s=-1 if k in('console','tablet') else 1; wrist=(a[:,0]-x1 if s<0 else x0-a[:,0]); w=sm(1-(wrist-(1. if k!='bag' else -1.2))/(4. if k!='bag' else 2.2))*sm((a[:,1]-(fl+y0-3.5))/2.5); w*=np.where(a[:,1]>fl,sm((zb-.05-a[:,2])/.7),sm(((1.4 if k!='bag' else 2.6)-a[:,2])/1.8)); w*=np.where(a[:,2]>zb-.05,sm((fl-.1-a[:,1])/.6),1.)      # the floor of the slot itself never moves
    if k=='bag': w*=1-sm((a[:,0]-6.6)/.7)*sm((1.5-np.abs(a[:,1]-fl))/.7)      # the little finger's tip keeps its round cap
    b=a.copy()
    for _ in range(3):
        n=np.stack([g_(b) for g_ in D],1); n/=np.linalg.norm(n,axis=1)[:,None]+1e-9; e=np.nan_to_num(I(b)); b-=np.clip(e,-.9,.9)[:,None]*n
    d=(b-a)*w[:,None]; print(k,'points',int((np.linalg.norm(d,axis=1)>.01).sum()),'moved up to',round(float(np.linalg.norm(d,axis=1).max()),2),'mm'); U[i]=V[i]+d@R.T
n0=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); n1=np.cross(U[F[:,1]]-U[F[:,0]],U[F[:,2]]-U[F[:,0]]); ar=np.linalg.norm(n0,axis=1); print('triangles turned over',int((((n0*n1).sum(1)<0)&(ar>2e-3)).sum()),'closed',mk(U,F).status()); np.savez(sys.argv[2],v=U.astype(np.float32),f=F.astype(np.int32),l=L.astype(np.int16))
