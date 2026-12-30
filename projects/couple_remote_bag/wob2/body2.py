"""body2.py [LEAN | 0 = leave the back of the dress as it is (her choice of look: a cut there is seen under the hair)] : HER body printed new, neck and body ONE piece, the low spring well and the square hole inside the neck (owner 31 Dec 02:20 "Her neck is glued to body and i think it's need reprint because i don't want it too look 2 piece or odd").
Same body, same paint, same soles as before (fits the printed base); the hidden back of the dress gives the hair room to swing LEAN degrees (only red, never nearer than 0.9 mm to skin, bag or phone).  -> wob2/w/w_body.npz"""
import sys; sys.path[:0]=['scripts','scripts/auto','projects/couple_remote_bag/heads','projects/couple_remote_bag/wob2']; import numpy as np,manifold3d as mf,seat,wob2 as q; from paint_bool import Paint,biggest; from scipy.spatial import cKDTree
M=mf.Manifold; L=float(sys.argv[1]) if len(sys.argv)>1 else 0.; z=np.load(q.D+'w_body_u2.npz'); P=Paint(); b=P.add(z['v'],z['f'],z['l']); x,y=q.AX['w']; ZN=q.ZNK['w']; pv=(x,y,ZN-q.DW+q.LF/2)
def turned(m,t,ph,p=pv): return m.translate((-p[0],-p[1],-p[2])).rotate((0,0,-ph)).rotate((0,t,0)).rotate((0,0,ph)).translate(p)
nk=seat.neck_shape('w',.17).trim_by_plane((0,0,-1),-75.5)+q.cyl(13.74,1.6,75.49,13.4).translate((*q.NAX['w'],0))+seat.neck_shape('w',0.); inner=q.neck_tool('w')
v,f,l=z['v'],z['f'],z['l']; hz=np.load(q.O+'w_head.npz'); hd=M(mf.Mesh(hz['v'].astype(np.float32),hz['f'].astype(np.uint32))).simplify(.04).translate((-q.HO['w'][0],-q.HO['w'][1],0)); low=hd.trim_by_plane((0,0,-1),-77.); sweep=M() if L<=0 else M.batch_boolean([turned(low,t,ph) for t in(L*.45,L*.7,L*.87,L) for ph in range(0,360,15)],mf.OpType.Add); bp=M(mf.Mesh(v.astype(np.float32),f.astype(np.uint32))).trim_by_plane((0,0,1),44.).simplify(.03); cut=sweep^bp; c=v[f].mean(1); near=(l!=4)&(c[:,2]>44)&(c[:,2]<79); keep=[u for u in cut.decompose() if u.volume()>.02] if L>0 else []; [print('  dress back gives %.1f mm3'%u.volume(),[round(a) for a in u.bounding_box()]) for u in keep]
pr=c[near]; pr=pr[cKDTree(np.vstack([np.asarray(u.to_mesh().vert_properties)[:,:3] for u in keep])).query(pr)[0]<1.3][::20] if keep else pr[:0]; prot=M.batch_boolean([M.cube((1.8,1.8,1.8),True).translate(tuple(a)) for a in pr],mf.OpType.Add) if len(pr) else M(); print('  points protected',len(pr))
r=biggest((b+P.solid(nk,0))-P.solid(inner,0)-P.solid((sweep^M.cube((60,40,40)).translate((-52,-3,47)))-prot,4)); V,F,LB,N=P.out(r); np.savez(q.O+'w_body.npz',v=V,f=F,l=LB,new=N)
ar=lambda v,f,l,k:np.linalg.norm(np.cross(v[f[l==k][:,1]]-v[f[l==k][:,0]],v[f[l==k][:,2]]-v[f[l==k][:,0]]),axis=1).sum()/2
print('body cm3 %.1f, height %.2f to %.2f'%(r.volume()/1000,V[:,2].min(),V[:,2].max()),'| mm2 before / after:',{n:(round(ar(v,f,l,k)),round(ar(V,F,LB,k))) for k,n in enumerate(('skin','black','white','blue','red'))})
nb=M(mf.Mesh(V.astype(np.float32),F.astype(np.uint32))); m2=nb.trim_by_plane((0,0,1),44.).simplify(.03); res=[]
for ph in range(0,360,45):
    a,e=0,20
    while e-a>.5:
        g=(a+e)/2
        if (turned(hd,g,ph)^m2).volume()>.02: e=g
        else: a=g
    res.append((ph,round(a,1)))
print('free lean now',res,'| air at rest %.2f'%hd.min_gap(m2,6.)); g=q.stand(q.spring(*q.SPR['2'],notch=2)[0],'w'); print('spring in her neck: overlap %.3f'%(g^nb).volume(),'way in',[round((g.translate((0,0,u))^nb).volume(),3) for u in(1,4,9)]); s=nb.slice(75.).to_polygons(); print('outlines of the neck at 74.8, 75.2, 77:',[len(nb.trim_by_plane((0,0,1),74.).slice(h).to_polygons()) for h in(74.8,75.2,77.)])
