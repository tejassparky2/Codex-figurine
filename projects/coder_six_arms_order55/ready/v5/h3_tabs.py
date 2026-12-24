"""h3_tabs.py : the connector is PART OF THE PIECE (owner 2026-12-24, slicer photo: "Why the connectors printing seperate i want them print together so i can glue slide in hand and it fits and stays perfectly please see how slicer connectors works" = the "plug" of the slicer's cut tool).
Tab on the lower edge of console, code screen and bag, 6 mm wide, 3.0 mm deep in the palm, printed flat with the piece, no support: console and screen from the plate up (0 - 3.2 mm), the bag's with a 45 degree underside (its palm starts farther in).
Slot in the palm = the tab + 0.22 mm all round (0.15 left only 0.06 mm as printed at the bag, scripts/qa/printed_plug.py), 3.3 deep, mouth opened 0.3 mm.   v5/n2b.npz -> v5/n3.npz ; ready/p/<piece>.npz -> v5/p/<piece>.npz ; plate -> v5/p/g_<colour>.npz"""
import sys, numpy as np; sys.path[:0]=['projects/coder_six_arms_order55/ready/v5']; from h1_palms import *; from shapes import COL
J='projects/coder_six_arms_order55/ready/'; DEEP,GAP,CL=3.0,.4,.22; CS=M.CrossSection
TABS={'console':(-.25,5.6,3.2,0),'tablet':(.95,6.0,3.2,0),'bag':(-1.1,6.0,4.4,1)}      # middle x, width, top z, 1 = sloped underside
KEYS=TABS
def side(ramp,top,inside,tip,c=.3):
    """outline seen from the side: first number = way out from the piece's edge (negative = inside the piece), second = z"""
    if ramp: return CS([[(-inside,0.),(0.,0.),(tip,tip),(tip,top-c),(tip-c,top),(-inside,top)]],M.FillRule.NonZero)
    return CS([[(-inside,0.),(tip-c,0.),(tip,c),(tip,top-c),(tip-c,top),(-inside,top)]],M.FillRule.NonZero)
def solid(cs,x,w,lo):          # (way out, z) -> piece frame, w wide around x
    m=M.Manifold.extrude(cs,w).transform(np.array([[0,0,1,x-w/2],[-1,0,0,lo],[0,1,0,0]],float)); return m if m.volume()>0 else M.Manifold.extrude(cs,w).mirror((0,0,1)).transform(np.array([[0,0,1,x+w/2],[-1,0,0,lo],[0,1,0,0]],float))
def edge(k): return float(np.load(J+f'p/{k}.npz')['v'][:,1].min())
def tab(k): x,w,top,r=TABS[k]; return solid(side(r,top,.8,GAP+DEEP),x,w,edge(k))
def slot(k):
    x,w,top,r=TABS[k]; lo=edge(k); s=side(r,top,1.2,GAP+DEEP+.05,0.05).offset(CL,M.JoinType.Miter,2); s=s+s.translate((0,-.05)); body=solid(s,x,w+2*CL,lo); m=solid(s.offset(.3,M.JoinType.Miter,2),x,w+2*CL+.6,lo)^M.Manifold.cube((60,.35+3,60)).translate((-30,lo-GAP-.35,-30)); f=M.Manifold.hull(body^M.Manifold.cube((60,.02,60)).translate((-30,lo-GAP-.36,-30))); return (body+M.Manifold.hull(f+(m^M.Manifold.cube((60,.4,60)).translate((-30,lo-GAP,-30)))))-M.Manifold.cube((60,40,60)).translate((-30,lo-GAP+.5,-30))
if __name__=='__main__':
    z=np.load(J+'v5/n2b.npz'); V,F,L0=z['v'],z['f'].astype(np.int64),z['l'].astype(int); man=mk(V,F); new=man; G={}
    for k,(x,w,top,r) in TABS.items():
        R,t=B.pose(k); t=t-[0,0,2.]; q=np.load(J+f'p/{k}.npz'); v=q['v']; new=new-slot(k).transform(np.c_[R,t]); T=tab(k); base=COL.index('red' if k=='bag' else 'black'); parts={int(c):mk(v,q['f'][q['l']==c]) for c in np.unique(q['l'])}
        others=M.Manifold.batch_boolean([m for c,m in parts.items() if c!=base],M.OpType.Add); parts[base]=parts[base]+(T-others); print(k,'tab',[round(float(a),2) for a in T.bounding_box()],round(T.volume(),1),'mm3, piece in',len(parts[base].decompose()),'part(s) of its base colour'); vs,fs,ls=[],[],[]; n=0
        for c,m in parts.items(): g=m.to_mesh(); u=np.asarray(g.vert_properties)[:,:3]; f=np.asarray(g.tri_verts); vs.append(u); fs.append(f+n); ls.append(np.full(len(f),c)); n+=len(u); G.setdefault(COL[c],[]).append(m.translate(({'console':-32,'tablet':2,'bag':32}[k],0,0)))
        np.savez(J+f'v5/p/{k}.npz',v=np.vstack(vs).astype(np.float32),f=np.vstack(fs).astype(np.int32),l=np.concatenate(ls).astype(np.int16))
    for c,ms in G.items(): m=M.Manifold.batch_boolean(ms,M.OpType.Add); g=m.to_mesh(); np.savez(J+f'v5/p/g_{c}.npz',v=np.asarray(g.vert_properties)[:,:3].astype(np.float32),f=np.asarray(g.tri_verts).astype(np.int32)); print('plate',c,round(m.volume(),1),'mm3')
    print(new.status(),[round(p.volume(),2) for p in new.decompose()][:4],'out of the man',round(man.volume()-new.volume(),1),'mm3'); new=max(new.decompose(),key=lambda p:p.volume()); g=new.to_mesh(); v=np.asarray(g.vert_properties)[:,:3]; f=np.asarray(g.tri_verts).astype(np.int64); d,i=cKDTree(V[F].mean(1)).query(v[f].mean(1)); l=L0[i].copy()
    for k,(x,w,top,r) in TABS.items(): R,t=B.pose(k); t=t-[0,0,2.]; p=(v[f].mean(1)-t)@R; lo=edge(k); l[(np.abs(p[:,0]-x)<w/2+.6)&(p[:,2]>-.6)&(p[:,2]<top+.6)&(p[:,1]<lo)&(p[:,1]>lo-GAP-DEEP-.5)]=0
    np.savez(J+'v5/n3.npz',v=v.astype(np.float32),f=f.astype(np.int32),l=l.astype(np.int16)); print('n3',len(f))
