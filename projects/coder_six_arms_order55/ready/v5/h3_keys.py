"""h3_keys.py : ONE printed connector for all three loose pieces (owner 2026-12-24: "can't you print connector and right hole to fit in prints it self so it slides perfectly and glues both side in connector hole and hand palm so it stays strong").
Key 6.0 x 2.0 x 7.0 mm, printed lying flat (layers run along it), edges broken 0.3 mm.  Slot 6.3 x 2.3 x 3.2 deep in the palm, 6.3 x 2.4 x 4.2 deep in the lower edge of the piece; both straight along the way the piece drops in.
v5/n2b.npz -> v5/n3.npz ; ready/p/<piece>.npz -> v5/p/<piece>.npz ; plate with the 3 pieces + 5 keys (2 spare) -> v5/p/g_<colour>.npz"""
import sys, json, numpy as np; sys.path[:0]=['projects/coder_six_arms_order55/ready/v5']; from h1_palms import *; from shapes import COL
J='projects/coder_six_arms_order55/ready/'; KW,KT,KL=6.0,2.0,7.0; HD,PD,CL=3.2,4.2,.15
KEYS={'console':(-.1,2.0),'tablet':(.7,2.0),'bag':(-3.9,3.2)}      # middle x, z in the piece's frame
def block(x,z,y0,y1,w,t): return M.Manifold.cube((w,y1-y0,t)).translate((x-w/2,y0,z-t/2))
def key(c=.3):                                                              # lying on the plate, middle at 0,0
    lay=lambda d,z,hh: M.Manifold.cube((KW-2*d,KL-2*d,hh)).translate((-KW/2+d,-KL/2+d,z)); return M.Manifold.hull(lay(0,c,KT-2*c)+lay(c,0,KT))
def placed(k,lift=0.):                                                       # the key where it sits, in the piece's frame (standing on the bottom of the palm slot + 0.1)
    x,z=KEYS[k]; lo=float(np.load(J+f'p/{k}.npz')['v'][:,1].min()); return key().translate((x,lo-.4-HD+.1+KL/2+lift,z-KT/2))
if __name__=='__main__':
    z=np.load(J+'v5/n2b.npz'); V,F,L0=z['v'],z['f'].astype(np.int64),z['l'].astype(int); man=mk(V,F); new=man; G={}
    for k,(x,zz) in KEYS.items():
        R,t=B.pose(k); t=t-[0,0,2.]; q=np.load(J+f'p/{k}.npz'); v=q['v']; lo=float(v[:,1].min()); fl=lo-.4
        hol=block(x,zz,fl-HD,fl+.6,KW+2*CL,KT+2*CL)+M.Manifold.hull(block(x,zz,fl-.35,fl-.34,KW+2*CL,KT+2*CL)+block(x,zz,fl,fl+.6,KW+2*CL+.7,KT+2*CL+.5)); new=new-hol.transform(np.c_[R,t]); ph=block(x,zz,lo-1,lo+PD,KW+2*CL,KT+.4); vs,fs,ls=[],[],[]; n=0
        for c in np.unique(q['l']):
            m=mk(v,q['f'][q['l']==c]); cut=(m^ph).volume(); m=m-ph; print('  ',k,COL[int(c)],'cut',round(cut,1),'mm3') if cut>.01 else None; g=m.to_mesh(); w=np.asarray(g.vert_properties)[:,:3]; f=np.asarray(g.tri_verts); vs.append(w); fs.append(f+n); ls.append(np.full(len(f),c)); n+=len(w); G.setdefault(COL[int(c)],[]).append(m.translate(({'console':-32,'tablet':2,'bag':32}[k],0,0)))
        np.savez(J+f'v5/p/{k}.npz',v=np.vstack(vs).astype(np.float32),f=np.vstack(fs).astype(np.int32),l=np.concatenate(ls).astype(np.int16))
    for i in range(5): G['black'].append(key().translate((-28+14*i,-25,0)))
    for c,ms in G.items(): m=M.Manifold.batch_boolean(ms,M.OpType.Add); g=m.to_mesh(); np.savez(J+f'v5/p/g_{c}.npz',v=np.asarray(g.vert_properties)[:,:3].astype(np.float32),f=np.asarray(g.tri_verts).astype(np.int32)); print('plate',c,round(m.volume(),1),'mm3')
    print(new.status(),[round(p.volume(),2) for p in new.decompose()][:4],'out of the man',round(man.volume()-new.volume(),1),'mm3'); new=max(new.decompose(),key=lambda p:p.volume()); g=new.to_mesh(); v=np.asarray(g.vert_properties)[:,:3]; f=np.asarray(g.tri_verts).astype(np.int64); d,i=cKDTree(V[F].mean(1)).query(v[f].mean(1)); l=L0[i].copy()
    for k,(x,zz) in KEYS.items(): R,t=B.pose(k); t=t-[0,0,2.]; p=(v[f].mean(1)-t)@R; lo=float(np.load(J+f'p/{k}.npz')['v'][:,1].min()); l[(np.abs(p[:,0]-x)<KW/2+.7)&(np.abs(p[:,2]-zz)<KT/2+.6)&(p[:,1]<lo)&(p[:,1]>lo-.4-HD-.3)]=0
    np.savez(J+'v5/n3.npz',v=v.astype(np.float32),f=f.astype(np.int32),l=l.astype(np.int16)); print('n3',len(f))
