"""mass4.py w|m "x,y of the measured balance error" measuredW [target g] : moves the solid box so that the head from the real G-code (weigh_u1.py) hangs straight.  Voxel model of mass2.py, corrected by what the slice of the present box really gave."""
import sys; sys.path[:0]=['projects/couple_remote_bag/wob2']; import numpy as np,manifold3d as mf,cv2,json,wob2 as q; from scipy import ndimage as nd
k=sys.argv[1]; er=np.array([float(t) for t in sys.argv[2].split(',')]); WM=float(sys.argv[3]); TG=float(sys.argv[4]) if len(sys.argv)>4 else 20.; F={'w':'w_mass_keep.json','m':'m_mass.json'}[k]; j=json.load(open(q.O+F)); z=np.load(q.O+k+'_head.npz'); h=mf.Manifold(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32))); s=.6; b=h.bounding_box(); lo=np.array(b[:3])-1; n=((np.array(b[3:])+1-lo)/s).astype(int); S=np.zeros(n,bool)
for i in range(n[2]):
    im=np.zeros((n[0],n[1]),np.uint8); pl=h.slice(lo[2]+s*(i+.5)).to_polygons()
    if pl: cv2.fillPoly(im,[np.round(((np.array(p)[:,[1,0]]-lo[[1,0]])/s-.5)*16).astype(np.int32).reshape(-1,1,2) for p in pl],1,shift=4)
    S[:,:,i]=im>0
E=nd.distance_transform_edt(S)*s; I=np.argwhere(S); X=lo+s*(I+.5); wall=E[S]<=1.26; g0=np.where(wall,1.,.1)*s**3*1.24e-3; ad=np.where(wall,0,.9)*s**3*1.24e-3; ax=np.array(q.AX[k])+q.HO[k]
def box(B): return ((X>B[:3])&(X<B[3:])).all(1)
def val(B): g=g0+ad*box(B); return g.sum(),(g[:,None]*X).sum(0)
B0=np.array(j['box']); W0,M0=val(B0); cm=ax+er; print('model now %.1f g, beside the spring'%W0,(M0/W0)[:2]-ax,'| slice %.1f g'%WM,er); fW=WM-W0; fM=np.r_[cm*WM,0]-np.r_[M0[:2],0]
best=None; x0s=np.arange(b[0]-1,b[3]-6,1.); 
for x0 in x0s:
    for x1 in ((b[3]+1,) if x0>b[0]+1 else np.arange(b[0]+12,b[3]+2,1.)):
        for y1 in np.arange(B0[4]-5,B0[4]+9,1.):
            for z0 in np.arange(B0[2]-6,B0[2]+12,1.5):
                B=B0.copy(); B[0],B[3],B[4],B[2]=x0,x1,y1,z0; W,M=val(B); W+=fW
                if abs(W-TG)>.6: continue
                e=(M[:2]+fM[:2])/W-ax; sc=np.hypot(*e)+.05*abs(W-TG)
                if best is None or sc<best[0]: best=(sc,B,W,e)
print('new box',best[1].round(1),'%.1f g'%best[2],'beside the spring',best[3].round(3)); json.dump(dict(box=best[1].tolist(),W=best[2]),open(f'projects/couple_remote_bag/wob2/u4/{k}_box.json','w'))
