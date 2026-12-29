"""why_loose.py : the test block cut open: necks sit 10 mm deep and hold, the head holder sits 3 mm deep and needs glue -> renders/Why-one-is-loose.jpg"""
import sys, runpy; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, manifold3d as mf, seat
g=runpy.run_path('projects/couple_remote_bag/heads/test_steps.py'); M,shot,card,tag,nk,turn,hold,H0,F=[g[k] for k in ('M','shot','card','tag','nk','turn','hold','H0','F')]; SK,WIRE,DISC,RED,GLUE,WATER,CAP,GREY=range(8)
z=np.load('projects/couple_remote_bag/heads/a1/w/p_block.npz'); v=z['v']-[(z['v'][:,0].min()+z['v'][:,0].max())/2,(z['v'][:,1].min()+z['v'][:,1].max())/2,0]; v=np.c_[v[:,1],-v[:,0],v[:,2]]; blk=mf.Manifold(mf.Mesh(v.astype(np.float32),z['f'].astype(np.uint32)))
half=lambda m:m.trim_by_plane((0,1,0),0.); pl=turn(hold).translate((19,0,H0-.6)); hole=turn(seat.pocket(0,0,0,0).rotate((180,0,0))).translate((19,0,seat.FREE+H0-.6)); glue=(hole^mf.Manifold.cube((13.8,13.8,3.7),True).translate((19,0,H0-.6-1.85)))-pl-seat.cyl(10.6,2,H0-1.35).translate((19,0,0))
P=[M(half(blk),GREY),M(half(nk('w').translate((-19,0,0))),SK),M(half(nk('m')),SK),M(half(pl),SK),M(half(glue),GLUE)]
W,H=1500,1150; im=shot(P,[-30,30,-1,9,0,32],W,H-330,elev=8); o,d=card(im,'?','Why one falls out: the block cut open',W,H,top=150)
tag(d,455,H-105,'2 necks: 10 mm deep.\nThey grip by themselves',c='#0A7A3D'); tag(d,1165,H-105,'Head holder: only 3 mm deep.\nIt needs GLUE (green)',c='#D81E1E',b='#D81E1E'); o.save('projects/couple_remote_bag/renders/Why-one-is-loose.jpg',quality=93)
