"""h2b_floor.py : v5/n2.npz -> v5/n2b.npz.  The notch between palm and front fingers under each loose piece is filled up to the slot floor (closing, 2.6 mm ball): more plastic round the connector slot, more floor to glue on.  Hidden under the piece."""
import sys, numpy as np; sys.path[:0]=['projects/coder_six_arms_order55/ready/v5']; from h1_palms import *; J='projects/coder_six_arms_order55/ready/'
z=np.load(J+'v5/n2.npz'); V,F,L0=z['v'],z['f'].astype(np.int64),z['l'].astype(int); man=mk(V,F); new=man
for k in ('console','tablet','bag'):
    R,t=B.pose(k); t=t-[0,0,2.]; q=np.load(J+f'p/{k}.npz')['v']; T=float(q[:,2].max()); fl=float(q[:,1].min())-.4; x0,x1,_=HAND[k]; loc=man.translate(tuple(-t)).transform(np.c_[R.T,np.zeros(3)]); X=np.arange(x0-3,x1+5,h); Y=np.arange(fl-9,fl+7,h); Z=np.arange(-7,T+7,h); G=grid(loc,X,Y,Z)
    slot=(Y>fl)[None,:,None]&((Z>-.2)&(Z<T+.2))[None,None,:]; E=G|slot; Q=np.pad(E,16,mode='edge'); r=2.6; C=ndi.distance_transform_edt(~Q)*h<=r; C=(ndi.distance_transform_edt(C)*h>r)[16:-16,16:-16,16:-16]; add=C&~E&((Y<fl+.1)&(Y>fl-4))[None,:,None]&((Z>-.4)&(Z<T+1.2))[None,None,:]&(np.abs(X-{'console':-.1,'tablet':.7,'bag':-3.9}[k])<4.1)[:,None,None]      # only round the connector: farther out it frayed the thumb web
    lab,n=ndi.label(add); keep=np.zeros_like(add)
    for j in range(1,n+1): keep|=(lab==j) if (lab==j).sum()*h**3>1.5 else False
    body=ndi.binary_dilation(keep,iterations=2)&(G|keep); phi=ndi.gaussian_filter(np.where(body,-1.,1.),.8); phi[[0,-1]]=1; phi[:,[0,-1]]=1; phi[:,:,[0,-1]]=1
    if not keep.any(): print(k,'nothing to fill'); continue
    v,f,_,_=marching_cubes(phi,0,spacing=(h,)*3); m=mk(v+[X[0],Y[0],Z[0]],f[:,::-1]); m=m if m.volume()>0 else mk(v+[X[0],Y[0],Z[0]],f); m=m-M.Manifold.cube((60,30,T+.4)).translate((-30,fl,-.2)); m=m.transform(np.c_[R,t]); print(k,'filled',round((m-new).volume(),1),'mm3'); new=new+m
new=max(new.decompose(),key=lambda p:p.volume()); g=new.to_mesh(); v=np.asarray(g.vert_properties)[:,:3]; f=np.asarray(g.tri_verts).astype(np.int64); d,i=cKDTree(V[F].mean(1)).query(v[f].mean(1)); l=L0[i].copy(); print(new.status(),'new faces',{int(c):int(((d>.02)&(l==c)).sum()) for c in np.unique(l[d>.02])}); np.savez(J+'v5/n2b.npz',v=v.astype(np.float32),f=f.astype(np.int32),l=l.astype(np.int16))
