"""lip_start.py IN.npz OUT.npz : the lowest tips of the moustache hang 0.2-0.3 mm lower than the place where it grows out of the lip, so their first line started in the air.  The tips are pressed up by that much (a squeeze in height, faces and paint stay the same).
Tried before and rejected: a slope down to the lip (black block over the teeth), a filled slit (crumbs on the lip)."""
import sys; import numpy as np,manifold3d as mf; M=mf.Manifold; R=mf.JoinType.Round
z=np.load(sys.argv[1]); v,f,l=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int); S=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
fk=np.flatnonzero((v[f].mean(1)[:,1]<-13)&(abs(v[f].mean(1)[:,2]-163.5)<3)&(abs(v[f].mean(1)[:,0])<9)); must=np.zeros(len(v),bool); must[f[fk[l[fk]==1]]]=True
def loose(u,x0,x1,h=.16):
    m=M(mf.Mesh(u.astype(np.float32),f.astype(np.uint32)))^M.cube((18,10,5)).translate((-9,-22,161.5)); worst=(0,)
    for o in np.arange(0,h,.02):
        prev=m.slice(162.4+o-h)
        for q in np.arange(162.4+o,164.8,h):
            s=m.slice(q); w=prev.offset(.05,R)
            for p in s.decompose():
                b=p.bounds()
                if x0<(b[0]+b[2])/2<x1 and p.area()>.1 and (p^w).area()<.02*p.area()+.01: worst=max(worst,(round(p.area(),2),round(float(q),2),[round(t,1) for t in b]))
            prev=s
    return worst
def press(u,x0,x1,top,k=.12):
    w=must*S((u[:,0]-x0+.6)/.6)*S((x1+.6-u[:,0])/.6)*S((-16.2-u[:,1])/.8); d=np.where(u[:,2]<top,(top-u[:,2])*(1-k),0)*w; r=u.copy(); r[:,2]+=d*(u[:,2]>162.6); return r,d.max()
u=v
for x0,x1 in((-7,-1.),(1.,7.5)):
    print('side',x0,x1,'before',loose(u,x0,x1)); best=None
    for top in np.arange(163.3,164.0,.08):
        r,d=press(u,x0,x1,top); q=loose(r,x0,x1); print('  up to %.2f most %.2f mm loose'%(top,d),q)
        if best is None or q[0]<best[0]-.05: best=(q[0],top,r)
        if q[0]<.3: break
    u=best[2]; print('  taken',round(float(best[1]),2),'left',best[0],'mm2')
print('most moved %.2f mm, points %d'%(np.abs(u-v).max(),(np.abs(u-v).max(1)>.01).sum())); np.savez(sys.argv[2],v=u.astype(np.float32),f=z['f'],l=z['l'])
