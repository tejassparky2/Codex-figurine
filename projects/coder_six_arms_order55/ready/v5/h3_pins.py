"""h3_pins.py : connectors (owner 2026-12-24 "make sure all glues perfectly to hand if need use connectors"): straight bits of 1.75 mm filament, half in the lower edge of the piece, half in the palm.
Holes 2.1 mm in the hand (0.45 mm funnel at the mouth), 2.2 mm in the piece.  Every pin points straight down in the plane of the piece, so the piece drops onto the hand.
v5/n2.npz -> v5/n3.npz ; ready/p/<piece>.npz -> v5/p/<piece>.npz ; plate g -> v5/p/g_<colour>.npz"""
import sys, json, numpy as np; sys.path[:0]=['projects/coder_six_arms_order55/ready/v5']; from h1_palms import *; from shapes import COL
J='projects/coder_six_arms_order55/ready/'; IN=5.0        # mm of pin in the piece
PINS={'console':[(1.8,1.85,6.0)],'tablet':[(.5,1.85,3.3),(4.3,1.85,3.4)],'bag':[(-8.0,2.1,3.8),(-4.5,3.1,2.8)]}      # x, z in the piece's frame, depth in the hand
def rod(x,z,y0,y1,d,d2=None): return M.Manifold.cylinder(y1-y0,d/2,(d2 or d)/2,40).transform(np.array([[1,0,0,x],[0,0,1,y0],[0,-1,0,z]],float))
if __name__=='__main__':
    z=np.load(J+'v5/n2.npz'); V,F,L0=z['v'],z['f'].astype(np.int64),z['l'].astype(int); man=mk(V,F); new=man; out={}; G={}
    for k,ps in PINS.items():
        R,t=B.pose(k); t=t-[0,0,2.]; q=np.load(J+f'p/{k}.npz'); v=q['v']; lo=float(v[:,1].min()); fl=lo-.4; loc=man.translate(tuple(-t)).transform(np.c_[R.T,np.zeros(3)]); hol=M.Manifold(); ph=M.Manifold(); out[k]=[]
        for x,zz,d in ps:
            h_=rod(x,zz,fl-d,fl+.5,2.1)+rod(x,zz,fl-.45,fl+.01,2.1,3.0)+rod(x,zz,fl,fl+.5,3.0); hol=hol+h_; ph=ph+rod(x,zz,lo-1,lo+IN,2.2)
            wall=min(float(loc.min_gap(rod(x,zz,fl-d,fl-.5,.02),6)) if False else 9,9); out[k].append(dict(x=x,z=zz,in_hand=d,in_piece=IN,cut_mm=round(d+IN-.4,1)))
        new=new-hol.transform(np.c_[R,t]); vs,fs,ls=[],[],[]; n=0
        for c in np.unique(q['l']):
            m=mk(v,q['f'][q['l']==c])-ph; g=m.to_mesh(); w=np.asarray(g.vert_properties)[:,:3]; f=np.asarray(g.tri_verts); vs.append(w); fs.append(f+n); ls.append(np.full(len(f),c)); n+=len(w); G.setdefault(COL[int(c)],[]).append(m.translate(({'console':-32,'tablet':2,'bag':32}[k],0,0)))
        np.savez(J+f'v5/p/{k}.npz',v=np.vstack(vs).astype(np.float32),f=np.vstack(fs).astype(np.int32),l=np.concatenate(ls).astype(np.int16)); print(k,'taken out of the piece',round(sum((mk(v,q['f'][q['l']==c])^ph).volume() for c in np.unique(q['l'])),1),'mm3 in',[COL[int(c)] for c in np.unique(q['l']) if (mk(v,q['f'][q['l']==c])^ph).volume()>.01],out[k])
    for c,ms in G.items(): m=M.Manifold.batch_boolean(ms,M.OpType.Add); g=m.to_mesh(); np.savez(J+f'v5/p/g_{c}.npz',v=np.asarray(g.vert_properties)[:,:3].astype(np.float32),f=np.asarray(g.tri_verts).astype(np.int32)); print('plate',c,round(m.volume(),1),'mm3')
    print(new.status(),[round(p.volume(),2) for p in new.decompose()][:4],'out of the man',round(man.volume()-new.volume(),1),'mm3'); new=max(new.decompose(),key=lambda p:p.volume()); g=new.to_mesh(); v=np.asarray(g.vert_properties)[:,:3]; f=np.asarray(g.tri_verts).astype(np.int64); d,i=cKDTree(V[F].mean(1)).query(v[f].mean(1)); l=L0[i].copy()
    for k,ps in PINS.items():
        R,t=B.pose(k); t=t-[0,0,2.]; p=(v[f].mean(1)-t)@R; lo=float(np.load(J+f'p/{k}.npz')['v'][:,1].min())
        for x,zz,dd in ps: l[(np.hypot(p[:,0]-x,p[:,2]-zz)<1.6)&(p[:,1]<lo)&(p[:,1]>lo-.4-dd-.3)]=0
    np.savez(J+'v5/n3.npz',v=v.astype(np.float32),f=f.astype(np.int32),l=l.astype(np.int16)); json.dump(out,open(J+'v5/pins.json','w'),indent=1); print('n3',len(f))
    # does the hole stay inside the hand?  least plastic between the hole and the skin
    T=cKDTree(V[F].mean(1))
    for k,ps in PINS.items():
        R,t=B.pose(k); t=t-[0,0,2.]; fl=float(np.load(J+f'p/{k}.npz')['v'][:,1].min())-.4
        for x,zz,dd in ps: y=np.arange(fl-dd,fl-1.4,.2); P=np.c_[np.full(len(y),x),y,np.full(len(y),zz)]@R.T+t; print(k,(x,zz),'wall round the hole at least',round(float(T.query(P)[0].min())-1.05,2),'mm')
