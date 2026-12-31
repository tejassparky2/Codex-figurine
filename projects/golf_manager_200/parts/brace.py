"""brace.py : flat gold plate behind the five flag poles (owner 31 Dec 18:29: all parts strong for support removal, shipping, handling).
All poles have their flat back in one plane; the plate is glued on them from behind, stays inside the poles' own outline (stepped like the flags), so from the front only the narrow gaps between the poles show gold.
-> parts/a/brace.npz (lying, flat on the plate), brace_up.npz (in place), and the push-in simulation from behind"""
import json,numpy as np,manifold3d as mf; J='projects/golf_manager_200/'; O=J+'parts/a/'; M=mf.Manifold; CS=mf.CrossSection; mf.set_circular_segments(64)
B=json.load(open(J+'parts/b/poles.json')); X=B['x']; R=1.75; Y=B['y']+R; TOP=[171.9-15.85*i for i in range(5)]; T=2.4; Z0=78.6; HW=1.45
arr=lambda m,k=0:(lambda u:dict(v=np.asarray(u.vert_properties)[:,:3].astype(float),f=np.asarray(u.tri_verts).astype(np.int64),l=np.full(len(u.tri_verts),k)))(m.to_mesh())
c=CS()
for i in range(5): c=c+CS([[(X[0]-HW,Z0),(X[i]+HW,Z0),(X[i]+HW,TOP[i]-2.5),(X[0]-HW,TOP[i]-2.5)]],mf.FillRule.Positive)
c=c.offset(-.5,mf.JoinType.Round).offset(1.,mf.JoinType.Round).offset(-.5,mf.JoinType.Round); lie=M.extrude(c.translate((-X[0],-Z0)),T); up=M.extrude(c,T).rotate((90,0,0)).translate((0,Y+T+.12,0))
np.savez(O+'brace.npz',**arr(lie)); np.savez(O+'brace_up.npz',**arr(up)); b=up.bounding_box(); print('plate',np.round(b,1),'%.1f g'%(up.volume()/1000*1.24),'area %.0f mm2'%c.area())
def solid(p,lab=None): z=np.load(p); f=z['f'] if lab is None else z['f'][np.isin(z['l'],lab)]; m=M(mf.Mesh(np.asarray(z['v'],np.float32),np.asarray(f,np.uint32))); return m
fl=solid(O+'flags_3d.npz',[0]); bag=solid(O+'bag_up.npz'); print('status',fl.status(),bag.status())
for n,o in(('flags',fl),('bag',bag)): print(n,'overlap on the way in from behind',[round((up.translate((0,d,0))^o).volume(),3) for d in(30,20,12,8,5,3,1.5,.5,.1,0)],'gap in place %.2f'%up.min_gap(o,6))
