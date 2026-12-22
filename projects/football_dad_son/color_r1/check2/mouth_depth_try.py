import sys; sys.path.insert(0,'projects/football_dad_son/color_r1'); sys.path.insert(0,'projects/football_dad_son/color_r1/face'); sys.path.insert(0,'scripts')
import numpy as np, rv, hmap, job
from scipy import ndimage as ndi
z=np.load('projects/football_dad_son/color_r1/work/clean_m.npz'); V=z['v'].astype(float); F=z['f'].astype(np.int64); L0=z['l'].astype(np.int64)
o=np.array([27.5,-30,126.]); eu=np.array([1.,0,0]); ev=np.array([0,0,1.]); en=np.array([0,-1.,0])
c=V[F].mean(1); q=c-o; ca,cb,ch=q@eu,q@ev,q@en
near=np.linalg.norm(q,axis=1)<12
g=hmap.grid(V,F,near,o,eu,ev,en,ab=(0.,0.),half=6.0,ppm=80)
hm=hmap.sample(np.where(np.isfinite(g['h']),g['h'],-99),g,c,-99)
vis=near&(ch>=hm-0.3)
ell=((ca+0.4)/5.6)**2+((cb-0.0)/3.3)**2
ring=vis&(ell>1.15)&(ell<2.2)
X=np.c_[np.ones(ring.sum()),ca[ring],cb[ring],ca[ring]**2,ca[ring]*cb[ring],cb[ring]**2]
co=np.linalg.lstsq(X,ch[ring],rcond=None)[0]
fit=lambda a,b: co[0]+co[1]*a+co[2]*b+co[3]*a*a+co[4]*a*b+co[5]*b*b
print('fit coeffs',co.round(3),'ring rms',float(np.sqrt(np.mean((X@co-ch[ring])**2))))
tiles=[]
for D in (0.6,1.0,1.4):
    L=L0.copy(); m=near&(ell<1.3)&(ch<fit(ca,cb)-D)&(ch>-8)
    L[near&(ell<1.3)&(L==job.WHITE)]=job.SKIN; L[m]=job.WHITE
    lk=rv.Look(V,F,L)
    for y,e in ((0,0),(-35,0),(35,0),(-60,0),(0,-35)):
        tiles.append(rv.label(lk.shot((28.5,-30,126.3),4.5,y,e,360,mode='flat')[0],f'D{D} y{y} e{e}'))
rv.grid(tiles,5).save('projects/football_dad_son/color_r1/check2/mouth_depth.png')
