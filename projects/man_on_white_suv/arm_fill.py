"""arm_fill.py IN OUT : the arms of the sunglasses stood 0.5-1.6 mm off his temples (1.0 mm2 thin) -> the gap behind each arm is filled in skin colour, 0.3 mm lower than the arm at top and bottom: not seen from the front or the side.
(scripts/fragile_fix.py was tried first: it put ragged gold blocks round the rims, rejected.)"""
import sys,numpy as np,manifold3d as mf; M=mf.Manifold; z=np.load(sys.argv[1]); v,f,l=z['v'].astype(np.float32),z['f'].astype(np.uint32),z['l']; m=M(mf.Mesh(v,f,face_id=np.arange(len(f),dtype=np.uint32))); add=[]
assert m.status()==mf.Error.NoError,m.status()      # arm = the solid outside a line half way through the gap
for s in (1,-1):
    pts=[(11.15,-9.0),(12.0,-7.0),(12.75,-5.0),(13.25,-3.0),(13.62,-1.2),(13.9,.2),(18,.2),(18,-9.0)]; P=mf.CrossSection([np.array([(s*x,y) for x,y in pts])],mf.FillRule.NonZero); a=m^M.extrude(P,6.).translate((0,0,103.5))
    g=max(a.decompose(),key=lambda q:q.volume()); b=g.bounding_box(); g=g^g.translate((0,0,.3))^g.translate((0,0,-.3)); sweep=[g.translate((-s*d,0,0)) for d in np.arange(.15,2.01,.15)]; w=M.batch_boolean(sweep,mf.OpType.Add); add.append(w); print('side',s,'arm box',[round(q,1) for q in b],'fill %.1f mm3 outside the man'%((w-m).volume()))
o=M.batch_boolean([m]+add,mf.OpType.Add); o=max(o.decompose(),key=lambda q:q.volume()); u=o.to_mesh(); V=np.asarray(u.vert_properties)[:,:3].astype(float); F=np.asarray(u.tri_verts).astype(np.int64); fid=np.asarray(u.face_id); ri=np.asarray(u.run_index)//3; ro=np.asarray(u.run_original_id); r0=m.original_id() if m.original_id()>=0 else np.asarray(m.to_mesh().run_original_id)[0]; mine=np.zeros(len(F),bool)
for a_,b_,k in zip(ri[:-1],ri[1:],ro): mine[a_:b_]=(k==r0)
c=V[F].mean(1); L=np.where(mine,l[np.minimum(fid,len(l)-1)],0); q=(~mine)|((np.abs(c[:,0])>11)&(c[:,1]>-9)&(c[:,1]<.5)&(c[:,2]>103)&(c[:,2]<109.5))
print('new faces',int((~mine).sum()),'pieces',len(o.decompose()),o.status()); np.savez(sys.argv[2],v=V,f=F,l=L)
