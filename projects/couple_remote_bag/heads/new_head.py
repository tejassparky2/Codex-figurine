"""new_head.py SX SY [DEG] [UP] : NEW HEAD FOR HER, 30 Dec ~19:10 owner "Both should swing like that video".  Her old head hangs ~11 deg back by its own weight on the soft spring and has only 8 deg of room there (rest_lean.py, her_room.py): it would lie on her back.
New: the spring stands UNDER HER BALANCE POINT (hole moved by SX,SY in the head = the head sits that much further forward / right, hair further off her back) and DEG of free lean in every direction is taken from the inside of head and hair.
Paint of 29 Dec stays (paint_bool).  Works in the frame of the body.  -> w/w_head_n.npz, w/pin_cone.npz + weight, balance, room, thickness"""
import sys,math,time; sys.path[:0]=['scripts','scripts/auto','projects/couple_remote_bag/heads','projects/couple_remote_bag/twist']; A=[float(q) for q in sys.argv[1:]] if __name__=='__main__' else [-1.5,2.4]; sys.argv=['x','.10']
import runpy,io,contextlib,numpy as np,manifold3d as mf,trimesh,seat,pins as p,neck_ring as r; from paint_bool import Paint,biggest; import npz_store; t0=time.time(); M,cyl=mf.Manifold,seat.cyl
SX,SY=A[:2]; DEG=A[2] if len(A)>2 else 15.; UP=A[3] if len(A)>3 else p.UP; D='projects/couple_remote_bag/heads/w/'; x,y,zt,sink=seat.SEATS['w']; pl=zt+1; RIM=pl+r.TOP; ZS=pl+2*(p.BASE+3*.46)+p.MOVE; PD=13.
man=lambda n:(lambda z:M(mf.Mesh(z['v'].astype('f4'),z['f'].astype('u4'))))(np.load(D+n+'.npz')); rot=lambda a,ax:trimesh.transformations.rotation_matrix(math.radians(a),ax)[:3,:3]
def cone_pin(w,dots=0):                                  # stands on the tip of its cone: cone goes into the cone of the head, the pin looks out
    q=cyl(1.2,.01)+cyl(1.2,5.9,0,PD)+cyl(PD,1.6,5.89); e=p.pin(w,dots); e=e.trim_by_plane((0,0,1),p.BASE)+cyl(9.4,.02,p.BASE-.01); q=q+e.translate((0,0,7.48-p.BASE)); return q-cyl(p.TAIL,1.9,5.9).translate((3.62*math.cos(math.radians(20)),3.62*math.sin(math.radians(20)),0))
if __name__=='__main__':
    P=Paint(); z=np.load(D+'w_head_u1.npz'); T=np.array([-SX,-SY,UP]); H=P.add(z['v']+T,z['f'],z['l']); W0=man('woman').translate(tuple(T)); zp=zt+UP; X,Y=x-SX,y-SY
    old=seat.pocket(X,Y,79.7+UP,zp).trim_by_plane((0,0,1),79.7+UP)+cyl(19.6,12,79.7+UP).translate((X,Y,0)); fill=(old^W0); H=H+P.solid(fill,1); k=(seat.POCK-PD-.3)/2; c=ZS+1.6; hp=PD+2*seat.GAP
    new=cyl(seat.POCK,c-1.6-k-60,60)+cyl(seat.POCK,k+.02,c-1.6-k-.02,hp)+cyl(hp,1.62+.02,c-1.62)+cyl(hp,hp/2-.55,c-.005,1.1); new=new.translate((x,y,0)); H=H-P.solid(new,1); print('hole',round(time.time()-t0),'s',flush=True)
    co=(cyl(19.2,ZS-k-(RIM-.8),RIM-.8)-cyl(16.8,60,60)).translate((x,y,0)); H=H+P.solid(co.trim_by_plane((0,-1,0),-y+4.4),0)+P.solid(co.trim_by_plane((0,1,0),y-4.41),1)
    pv=np.array([x,y,pl+p.BASE+p.GRIP+p.MOVE/2]); ring=r.ring().translate((x,y,pl)); BD=(man('w_body_u2')+r.cutneck(man('w_neck'),x,y,zt)+ring).simplify(.08).trim_by_plane((0,0,1),H.bounding_box()[2]-8); S=[BD]
    for a,n in((DEG,16),(DEG*.6,8)):
        for q in range(n): R=rot(-a,(math.cos(2*math.pi*q/n),math.sin(2*math.pi*q/n),0)); S.append(BD.transform(np.c_[R,pv-R@pv]))
    sw=M.batch_boolean(S,mf.OpType.Add); cut=(H^sw).volume(); H=biggest(H-P.solid(sw.simplify(.03),1)); v,f,l,nw=P.out(H); q=v[f].mean(1); rr=np.hypot(q[:,0]-x,q[:,1]-y); l=l.copy(); l[nw&(q[:,1]<y-4.4)&(q[:,2]<84+UP)&(rr<12.5)]=0; np.savez(D+'w_head_n.npz',v=v,f=f,l=l,new=nw); print('taken from the inside for the swing',round(cut),'mm3 |',len(f),'faces',round(H.volume()/1000,2),'cm3',round(time.time()-t0),'s',flush=True)
    with contextlib.redirect_stdout(io.StringIO()): g=runpy.run_path('projects/couple_remote_bag/heads/wobble_check.py')
    def tri(m): u=m.to_mesh(); return trimesh.Trimesh(np.asarray(u.vert_properties[:,:3]),np.asarray(u.tri_verts),process=False)
    cp=cone_pin(6.7).rotate((180,0,0)).translate((x,y,ZS+7.48)); m,cm,J=g['body']([tri(H),tri(cp)]); print('weight',round(m*1e3,1),'g, balance beside the spring',np.round(cm[:2]-[x,y],2),'mm, height over the head pin plane',round(cm[2]-ZS,1),'| pin in the hole: overlap',round((cp^H).volume(),3),'gap',round(cp.min_gap(H,1),2)); np.savez(D+'w_head_n_mass.npz',m=m,cm=cm,J=J)
    e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); print('open edges',(np.unique(e,axis=0,return_counts=True)[1]!=2).sum(),'labels',np.unique(l),round(time.time()-t0),'s')
