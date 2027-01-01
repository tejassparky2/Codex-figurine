"""redo.py : two parts again (owner photos 2 Jan 02:0x): the red flag stuck on its pole (closed sleeve, 0.15 mm air) -> a CLIP that is put on from the front, open at the back, 0.35 mm air;
the gold line of the base, which had printed into the flag plate (they lay into each other on plate 3) -> printed alone.  -> parts/a/v_flag.npz, v_line.npz (plate), v_flag_up.npz (in place)"""
import json,numpy as np,manifold3d as mf; J='projects/golf_manager_200/parts/'; A=J+'a/'; M=mf.Manifold; CS=mf.CrossSection; mf.set_circular_segments(96); pl=json.load(open(A+'place.json')); fx,fy=pl['flag']; zt=pl['top']-13+66.1
def ld(n,lab=None): z=np.load(A+n+'.npz'); f=z['f'] if lab is None else z['f'][np.isin(z['l'],lab)]; return M(mf.Mesh(z['v'].astype(np.float32),f.astype(np.uint32)))
def save(n,m,k): u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); np.savez(A+n+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=f,l=np.full(len(f),k))
F=ld('pr_redflag'); r=2.0; g=.35; BW=1.0; ax=2.15+BW                     # axis of the pole over the plate; back wall 1.0
hole=(M.extrude(CS.circle(r+g)+CS([[(-r-g,-ax-1),(r+g,-ax-1),(r+g,0),(-r-g,0)]],mf.FillRule.NonZero),30,).rotate((90,0,0)).translate((0,3,ax)))
C=(F-hole).trim_by_plane((0,0,1),BW); C=max(C.decompose(),key=lambda m:m.volume()); print('clip',np.round(C.bounding_box(),2),'wall %.2f'%(3.35-r-g),'pieces',len((F-hole).trim_by_plane((0,0,1),BW).decompose()))
U=np.array([[1,0,0],[0,0,-1],[0,1,0]],float); rot=lambda m:m.transform(np.c_[U,np.zeros(3)]); up=rot(C).translate((fx,fy+3.15,zt-2.2))
allp=ld('pr_all',[5]).decompose(); rod=max(allp,key=lambda m:m.bounding_box()[5] if abs(m.bounding_box()[0]+92.5)<4 else -1)
print('put on from the front, overlap',[round((up.translate((0,-d,0))^rod).volume(),3) for d in(12,8,5,3,2,1,.5,0)],'room %.2f'%up.min_gap(rod,3)); save('v_flag_up',up,10)
b=C.bounding_box(); save('v_flag',C.translate((-90-(b[0]+b[3])/2,106-(b[1]+b[4])/2,-b[2])),10); L=ld('gold_line'); b=L.bounding_box(); save('v_line',L.translate((0,-60-(b[1]+b[4])/2,-b[2])),5); print('foot of the clip mm2 %.0f'%C.slice(BW+.1).area(),'glue band mm2 about %.0f'%(3.14*r*16.4))
