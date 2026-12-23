"""hold.py : how strongly the mug and the biscuit are held: area (mm2) of every bridge of material that crosses a thin skin round the part, and the force that would break it (PLA across the layers 30 MPa, bending at the bridge)"""
import numpy as np, manifold3d as M
z=np.load('projects/scarf_lady_labrador/split8/v24/w/lady/lady.npz'); V,F,L=z['v'].astype(np.float32),z['f'].astype(np.uint32),z['l']
S=M.Manifold(M.Mesh(vert_properties=np.array(V,np.float32,order='C'),tri_verts=np.array(F,np.uint32,order='C'))); print('solid',S.status(),round(S.volume()/1000,1),'cm3')
C=V[F].mean(1); m=(L==2)&(C[:,2]>90)&(C[:,2]<108)&(C[:,0]>-46)&(C[:,0]<-29); p=C[m]; rim=p[p[:,2]>104.2]; print('mug x',p[:,0].min(),p[:,0].max(),'y',p[:,1].min(),p[:,1].max(),'z',p[:,2].min(),p[:,2].max())
A=np.c_[2*rim[:,:2],np.ones(len(rim))]; s=np.linalg.lstsq(A,(rim[:,:2]**2).sum(1),rcond=None)[0]; c=s[:2]; r=np.hypot(*(p[:,:2]-c).T); hi=np.percentile(r[p[:,2]>101],98); print('centre',c.round(2),'rim radius',hi.round(2))
def shell(outer,inner,name):
    q=(outer-inner)^S; parts=q.decompose(); t=.1
    for k in sorted(parts,key=lambda k:-k.volume()):
        a=k.volume()/t
        if a<.4: continue
        b=k.bounding_box(); print('  ',name,'bridge %.1f mm2'%a,'x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f'%(b[0],b[3],b[1],b[4],b[2],b[5]))
# the mug with its slope: a hull a little bigger than its own outer skin
lo=p[(p[:,2]<94.5)]; T=[]
body=p[np.hypot(*(p[:,:2]-c).T)<hi+.25]; H=M.Manifold.hull_points([tuple(map(float,x)) for x in body[::7]]); print('mug hull',round(H.volume(),1),'mm3',np.round(H.bounding_box(),1).tolist())
g=lambda h,d: h.minkowski_sum(M.Manifold.sphere(d,16)) if d>0 else h
shell(g(H,.55),g(H,.45),'mug')
b=(L==4)&(C[:,0]>10); q=C[b]; print('biscuit x',q[:,0].min(),q[:,0].max(),'y',q[:,1].min(),q[:,1].max(),'z',q[:,2].min(),q[:,2].max()); h=M.Manifold.hull_points([tuple(map(float,x)) for x in q[::5]]); print('biscuit',round(h.volume(),1),'mm3'); shell(g(h,.45),g(h,.35),'biscuit')
# wall of the mug: solid thickness through the side at mid height
import sys; sys.path[:0]=['scripts','.']; from qa_az import render as RD
R=RD.EmbreeIds(V.astype(float),F.astype(np.int64)); out=[]
for zz in (97,99,101,103):
    for a in np.radians(np.arange(180,360,15)):
        d=np.array([np.cos(a),np.sin(a),0.]); o=np.array([c[0],c[1],zz]); i,t=R.cast(o[None],d[None].copy()); t=float(np.asarray(t)[0]); 
        if 2<t<hi: i2,t2=R.cast((o+d*(t+.02))[None],d[None].copy()); out.append(float(np.asarray(t2)[0])+.02)
print('mug wall mm: min',np.min(out).round(2),'median',np.median(out).round(2))
