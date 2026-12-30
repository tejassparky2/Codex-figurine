"""mass2.py w|m [target g] : where the head must be solid (100 %) so that both weigh the same and the weight stands over the spring; shift of the head for the rest.  3 walls 1.26 mm, 10 % elsewhere, 0.6 mm cells."""
import sys; sys.path[:0]=['projects/couple_remote_bag/wob2']; import numpy as np,manifold3d as mf,cv2,json,itertools,wob2 as q; from scipy import ndimage as nd
k=sys.argv[1]; TG=float(sys.argv[2]) if len(sys.argv)>2 else 20.; z=np.load(q.O+k+'_head.npz'); h=mf.Manifold(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32))); s=.6; b=h.bounding_box(); lo=np.array(b[:3])-1; n=((np.array(b[3:])+1-lo)/s).astype(int); S=np.zeros(n,bool)
for i in range(n[2]):
    im=np.zeros((n[0],n[1]),np.uint8); pl=h.slice(lo[2]+s*(i+.5)).to_polygons()
    if pl: cv2.fillPoly(im,[np.round(((np.array(p)[:,[1,0]]-lo[[1,0]])/s-.5)*16).astype(np.int32).reshape(-1,1,2) for p in pl],1,shift=4)
    S[:,:,i]=im>0
E=nd.distance_transform_edt(S)*s; I=np.argwhere(S); X=lo+s*(I+.5); VC=h.volume()/(len(I)*s**3); wall=E[S]<=1.26; m0=np.where(wall,1.,.1)*s**3*1.24e-3*VC; add=np.where(wall,0,.9)*s**3*1.24e-3*VC; ax=np.array(q.AX[k])+q.HO[k]; print(k,'at 10 %%: %.1f g, all solid %.1f g'%(m0.sum(),(m0+add).sum()))
def st(g): W=g.sum(); c=(g[:,None]*X).sum(0)/W; r=X-c; return W,c,[float((g*(r[:,a]**2+r[:,e]**2)).sum()) for a,e in((1,2),(0,2),(0,1))]
best=None; gx=np.arange(b[0],b[3],2.); gy=np.arange(b[1]+4,b[4]+2,1.5); gz=np.arange(b[2],b[5]-8,3.)
for xc,sx in [(a,1) for a in gx]+[(a,-1) for a in gx[3:]]:
    fx=(X[:,0]-xc)*sx>0
    for yc in gy:
        fy=fx&(X[:,1]<yc)
        for zc in gz:
            sel=fy&(X[:,2]>zc); W=m0.sum()+add[sel].sum()
            if abs(W-TG)>.5: continue
            g=m0+add*sel; c=(g[:,None]*X).sum(0)/W; e=c[:2]-ax+[.05,.55]; sc=np.hypot(e[0]*.6,e[1])+.25*abs(W-TG)-.04*(c[2]-q.ZNK[k])
            if best is None or sc<best[0]: best=(sc,xc,sx,yc,zc)
if best is None: sel=np.ones(len(X),bool); print('all solid')
else: _,xc,sx,yc,zc=best; sel=((X[:,0]-xc)*sx>0)&(X[:,1]<yc)&(X[:,2]>zc)
g=m0+add*sel; W,c,J=st(g); box=[float(v) for v in((b[0]-1,b[1]-1,b[2]-1,b[3]+1,b[4]+1,b[5]+1) if best is None else ((xc if sx>0 else b[0]-1),b[1]-1,zc,(b[3]+1 if sx>0 else xc),yc,b[5]+1))]
print('solid box',np.round(box,1),'-> %.1f g, balance point beside the spring x %.2f y %.2f, %.1f over the neck top, inertia'%(W,c[0]-ax[0],c[1]-ax[1],c[2]-q.ZNK[k]),np.round(J)); json.dump(dict(W=float(W),c=c.tolist(),J=J,box=box),open(q.O+k+'_mass.json','w'))
import math
pz=q.ZNK[k]-q.DW+q.LF/2; hh=c[2]-pz
for nm,sp in q.SPR.items():
    d=q.spring(*sp)[1]; o=[]
    for K,Jm in((d['K1'],J[1]),(d['K2'],J[0])):
        Lf=d['zig']; B=K*Lf; m=W/1e3; ht=c[2]-(pz+Lf/2); w=m*9.81; kk=B/Lf**3*np.array([[12,-6*Lf],[-6*Lf,4*Lf**2]])-w/Lf*np.array([[1.2,-Lf/10],[-Lf/10,2*Lf*Lf/15]])-np.array([[0,0],[0,w*ht]]); Mm=np.array([[m,m*ht],[m*ht,m*ht*ht+Jm*1e-3]]); ev=np.sort(np.linalg.eigvals(np.linalg.solve(Mm,kk*1e3)).real)[0]; o+=[math.sqrt(ev)/2/math.pi if ev>0 else -1,K/(w*hh)]
    print('  spring',nm,'side %.1f a second (stiff enough x %.1f), front-back %.1f (x %.1f)'%tuple(o))
