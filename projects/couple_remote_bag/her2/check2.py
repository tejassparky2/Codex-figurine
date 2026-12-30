"""check2.py : her new head: weight and balance point (3 walls 1.26 mm + 10 % infill, 0.5 mm cells), walls round the holes, free lean in 8 directions, bent folds in the well, swing."""
import sys; sys.path[:0]=['projects/couple_remote_bag/her2','projects/couple_remote_bag/heads','projects/man_on_white_suv/wobble']; import numpy as np,manifold3d as mf,math,cv2,her2 as h; from scipy import ndimage as nd
M=mf.Manifold; O=h.O
def man(n): z=np.load(O+n+'.npz'); return M(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32)))
hd,bo=man('head'),man('body'); print('closed',hd.status(),bo.status()); s=.5; b=hd.bounding_box(); lo=np.array(b[:3])-1; n=((np.array(b[3:])+1-lo)/s).astype(int); S=np.zeros(n,bool)
for i in range(n[2]):
    im=np.zeros((n[0],n[1]),np.uint8); pl=hd.slice(lo[2]+s*(i+.5)).to_polygons()
    if pl: cv2.fillPoly(im,[np.round(((np.array(p)[:,[1,0]]-lo[[1,0]])/s-.5)*16).astype(np.int32).reshape(-1,1,2) for p in pl],1,shift=4)
    S[:,:,i]=im>0
E=nd.distance_transform_edt(S)*s; m=np.where(S,np.where(E<=1.26,1.,.1),0)*s**3*1.24e-3; W=m.sum(); I=np.indices(S.shape); X=[lo[a]+s*(I[a]+.5) for a in range(3)]; c=[(m*q).sum()/W for q in X]; J=[(m*((X[p]-c[p])**2+(X[q]-c[q])**2)).sum() for p,q in((1,2),(0,2),(0,1))]
o=np.array([h.CX+h.OX,h.CY+h.OY]); print('head %.1f g, balance point beside the hole x %.2f y %.2f, height %.1f (spring middle %.1f), inertia'%(W,c[0]-o[0],c[1]-o[1],c[2],h.ZN+12),np.round(J)); np.save(O+'mass.npy',np.array([W,*c,*J]))
sk=h.hole().translate((*o,0)); full=hd+(sk+h.well().translate((*o,0))).trim_by_plane((0,0,1),h.ZN+13.1); out=M.cube((80,80,80),True).translate((-20,0,90))-full; print('least wall over / round the head hole %.2f mm'%sk.trim_by_plane((0,0,1),h.ZT+.5).min_gap(out,8.))
import man_wobble as w
def turned(m,t,ph,p): return m.translate((-p[0],-p[1],-p[2])).rotate((0,0,-ph)).rotate((0,t,0)).rotate((0,0,ph)).translate(p)
lh,lb=hd.simplify(.03),bo.trim_by_plane((0,0,1),40.).simplify(.03); pv=(*o,h.ZN+12); r={}
for ph,nm in((0,'her left'),(45,'left-back'),(90,'back'),(135,'right-back'),(180,'her right'),(225,'right-front'),(270,'front'),(315,'left-front')):
    a,z=0,20
    while z-a>.5:
        q=(a+z)/2
        if (turned(lh,q,ph,pv)^lb).volume()>.02: z=q
        else: a=q
    r[nm]=round(a,1)
print('free lean',r,'| touch at rest mm3',round((lh^lb).volume(),3),'air %.2f'%lh.min_gap(lb,6.))
for nm,p in w.SPR.items():
    mm,q=w.spring(*p); g=mm.translate((0,0,-w.T/2)).rotate((90,0,0)).translate((*o,h.ZN)); y0=(w.GAP-q['zig'])/2; res=[]
    for th in(8,12):
        wst=0
        for ph in range(0,360,45):
            H=turned(lh,th,ph,pv); ov=0
            for i in range(12):
                z0,z1=h.ZN+y0-.5+q['zig']*i/12,h.ZN+y0-.5+q['zig']*(i+1)/12+.01; f=(i+.5)/12; sl=g.trim_by_plane((0,0,1),z0).trim_by_plane((0,0,-1),-z1); dx=math.radians(th)*q['zig']*f*f/2; ov+=(turned(sl,th*f,ph,(*o,(z0+z1)/2)).translate((dx*math.cos(math.radians(ph)),dx*math.sin(math.radians(ph)),0))^H).volume()
            wst=max(wst,ov)
        res.append((th,round(wst,2)))
    w.ZN=h.ZN; w.GAP=24; fr,cc,ff,cf=w.modes(dict(q,Kx=q['Ky'],Ky=q['Kx']),W,c,J); k=W*9.81e-3*180/math.pi
    print(nm,'swings a second: side %.1f, front-back %.1f'%(fr,ff),'| hangs to the side %.1f, to the front %.1f deg'%(cc*k*(c[0]-o[0]),-cf*k*(c[1]-o[1])),'| folds touch the well at 8 / 12 deg:',res,'| at rest in the neck %.3f in the head %.3f'%((g^bo).volume(),(g.trim_by_plane((0,0,-1),-(h.ZT-1.5))^hd).volume()))
