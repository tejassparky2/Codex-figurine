"""room2.py [LEAN] : room for the swing.  Neck rim bevelled (hidden in the head), the hidden back of the dress takes back what the hair sweeps at LEAN degrees; skin, bag and phone are never touched (what is left there comes off the inside of the hair, never under 1.9 mm).  body.npz, head.npz -> body_r.npz, head_r.npz"""
import sys; sys.path[:0]=['scripts','scripts/auto','projects/couple_remote_bag/her2','projects/couple_remote_bag/heads']; import numpy as np,manifold3d as mf,her2 as h; from paint_bool import Paint,biggest; from scipy.spatial import cKDTree
M=mf.Manifold; O=h.O; L=float(sys.argv[1]) if len(sys.argv)>1 else 10.5; o=np.array([h.CX+h.OX,h.CY+h.OY]); pv=(*o,h.ZN+12)
def turned(m,t,ph,p=pv): return m.translate((-p[0],-p[1],-p[2])).rotate((0,0,-ph)).rotate((0,t,0)).rotate((0,0,ph)).translate(p)
zb,zh=np.load(O+'body.npz'),np.load(O+'head.npz'); P=Paint(); b=P.add(zb['v'],zb['f'],zb['l']); hd=P.add(zh['v'],zh['f'],zh['l']); area=lambda v,f,l,k:np.linalg.norm(np.cross(v[f[l==k][:,1]]-v[f[l==k][:,0]],v[f[l==k][:,2]]-v[f[l==k][:,0]]),axis=1).sum()/2
rim=h.cyl(40,6,h.ZN-3.2)-h.cyl(13.42,3.21,h.ZN-3.2,11.7); rim=rim^h.cyl(13.6,3.3,h.ZN-3.21); b1=b-P.solid(rim.translate((h.CX,h.CY,0)),0)
plain=M(mf.Mesh(zh['v'].astype(np.float32),zh['f'].astype(np.uint32))).simplify(.04); low=plain.trim_by_plane((0,0,-1),-79.); sweep=M.batch_boolean([turned(low,t,ph) for t in(L*.5,L) for ph in range(0,360,20)],mf.OpType.Add)
# only the dress may be cut: keep 0.7 mm away from skin, bag, phone
v,f,l=zb['v'],zb['f'],zb['l']; c=v[f].mean(1); near=(l!=4)&(c[:,2]>46)&(c[:,2]<79); T=cKDTree(c[near][::2]); 
bodyp=M(mf.Mesh(v.astype(np.float32),f.astype(np.uint32))).trim_by_plane((0,0,1),44.).simplify(.03); cut=sweep^bodyp; parts=sorted(cut.decompose(),key=lambda q:-q.volume()); keep=[]
for q in parts:
    if q.volume()<.02: continue
    p=np.asarray(q.to_mesh().vert_properties)[:,:3]; d=T.query(p)[0].min(); print('  dress to take back %.1f mm3'%q.volume(),[round(x) for x in q.bounding_box()],'distance to skin / bag / phone %.2f'%d); keep.append(q)
prot=M.batch_boolean([M.cube((.9,.9,.9),True).translate(tuple(a)) for a in c[near&(np.array(cKDTree(np.asarray(M.compose(keep).to_mesh().vert_properties)[:,:3]).query(c)[0])<1.2)][::25]],mf.OpType.Add) if keep else M()
b2=biggest(b1-P.solid((sweep^bodyp)-prot,4)); vb,fb,lb,nb=P.out(b2); np.savez(O+'body_r.npz',v=vb,f=fb,l=lb,new=nb)
for k,n in enumerate(('skin','black','white','blue','red')): print('  ',n,'mm2 before %.0f after %.0f'%(area(v,f,l,k),area(vb,fb,lb,k)))
bp=M(mf.Mesh(vb.astype(np.float32),fb.astype(np.uint32))).trim_by_plane((0,0,1),44.).simplify(.03); s2=M.batch_boolean([turned(bp.trim_by_plane((0,0,-1),-79.),-t,ph) for t in(L*.5,L) for ph in range(0,360,20)],mf.OpType.Add); tool=(s2^plain); print('hair to take off inside %.1f mm3'%tool.volume(),[(round(q.volume(),1),[round(x) for x in q.bounding_box()]) for q in sorted(tool.decompose(),key=lambda q:-q.volume())[:5]])
h2=biggest(hd-P.solid(tool,1)); vh,fh,lh,nh=P.out(h2); np.savez(O+'head_r.npz',v=vh,f=fh,l=lh,new=nh); print('head colours before / after',[(round(area(zh['v'],zh['f'],zh['l'],k)),round(area(vh,fh,lh,k))) for k in(0,1,2,4)])
