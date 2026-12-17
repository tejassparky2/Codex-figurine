"""narrowest section of neck, wrists, ankles, belt ends: planes turned to find the smallest cut through a point.  necks.py IN"""
import sys, numpy as np, trimesh
z=np.load(sys.argv[1]); m=trimesh.Trimesh(z["v"].astype(float),z["f"],process=False)
def sec(p,n,res=.1):      # cut by a plane, loops filled (even-odd) on a .1 mm picture, the island nearest the point (no shapely needed)
    from PIL import Image, ImageDraw; from scipy import ndimage as nd
    n=np.asarray(n,float)/np.linalg.norm(n); s=m.section(plane_origin=p,plane_normal=n)
    if s is None: return None
    a=np.cross(n,[0,0,1] if abs(n[2])<.9 else [1,0,0]); a/=np.linalg.norm(a); b=np.cross(n,a); H=300; im=np.zeros((2*H,2*H),bool)
    for d in s.discrete:
        q=np.c_[(d-p)@a,(d-p)@b]/res+H; t=Image.new("1",(2*H,2*H)); ImageDraw.Draw(t).polygon([tuple(x) for x in q],fill=1); im^=np.array(t)
    L,k=nd.label(im)
    if not k: return None
    yy,xx=np.nonzero(L); r=np.hypot(yy-H,xx-H); t=r.argmin()
    if r[t]*res>3: return None
    I=L==L[yy[t],xx[t]]; y,x=np.nonzero(I)
    if min(y.min(),x.min())==0 or max(y.max(),x.max())==2*H-1: return None
    c=np.c_[x,y]-[x.mean(),y.mean()]; _,_,W=np.linalg.svd(c,full_matrices=False); e=np.ptp(c@W.T,0)*res
    return I.sum()*res*res,e.min(),e.max(),p+a*(x.mean()-H)*res+b*(y.mean()-H)*res
def small(name,p0,ax,rng,step=1.):
    best=None; ax=np.array(ax,float)/np.linalg.norm(ax)
    for t in np.arange(*rng,step):
        r=sec(np.array(p0,float)+ax*t,ax)
        if r and (best is None or r[0]<best[0]): best=(*r,t)
    if best is None: print(name,"not hit"); return
    p=best[3]; rg=np.random.default_rng(0); n=ax
    for k in range(60):
        n2=n+rg.normal(size=3)*.25; n2/=np.linalg.norm(n2); r=sec(p,n2)
        if r and r[0]<best[0]: best=(*r,best[4]); n=n2; p=r[3]
    print(f"{name}: area {best[0]:.0f} mm2, {best[1]:.1f} x {best[2]:.1f} mm, at {best[3].round(1)}, normal {n.round(2)}")
for a in eval(sys.argv[2]): small(*a)
