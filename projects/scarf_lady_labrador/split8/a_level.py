"""a_level.py IN.npz OUT.npz : the old base's top is bowed 2 mm, so a flat cut would take 1.5 mm off some feet.  Bend it level first (only near the floor: full below z 11, nothing above z 40), floor = 9.6; then print what stands on it."""
import sys,numpy as np,manifold3d as m3
z=dict(np.load(sys.argv[1],allow_pickle=True)); v=z['v'].astype(float); f=z['f'].astype(np.int64); l=z['l'].astype(int); T=v[f]; n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); a=np.linalg.norm(n,axis=1)/2; n/=2*a[:,None]+1e-15; c=T.mean(1)
Q=lambda q:np.c_[np.ones(len(q)),q[:,0],q[:,1],q[:,0]**2,q[:,1]**2,q[:,0]*q[:,1],q[:,0]**3,q[:,1]**3,q[:,0]**2*q[:,1],q[:,0]*q[:,1]**2]
k=(l==1)&(n[:,2]>.98)&(c[:,2]>8.3)&(c[:,2]<10.8)
for _ in range(5): w=np.linalg.lstsq(Q(c[k])*a[k,None]**.5,c[k,2]*a[k]**.5,rcond=None)[0]; r=c[:,2]-Q(c)@w; k&=np.abs(r)<.15
h=Q(v)@w; t=np.clip((40-v[:,2])/29,0,1); t=t*t*(3-2*t); v[:,2]+=(9.6-h)*t; print('floor bend %.2f..%.2f mm'%((9.6-h).min(),(9.6-h).max())); z['v']=v.astype('f4'); np.savez(sys.argv[2],**z)
M=m3.Manifold(m3.Mesh(z['v'],f.astype('u4'))); print(M.status(),'volume %.1f cm3'%(M.volume()/1000))
for q in (9.75,9.9,10.1,10.4,11,12):
    s=M.slice(q); print('z',q,'outlines',sorted([round(p.area()) for p in s.decompose() if p.area()>1],reverse=True))
