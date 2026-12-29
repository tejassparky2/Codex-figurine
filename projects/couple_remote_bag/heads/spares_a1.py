"""spares_a1.py : 3 more head holders + 4 lock discs (the owner used up two holders in tests, 29 Dec) -> heads/a1/w/q_*.npz
The holders keep the tested seat and the 13 mm width; the long bevel on the back is gone (it hung in the air beside the plate: rule holds-plate), so they are 2.2 mm high instead of 3.4 and still fit the holes in both heads."""
import sys; sys.path[:0]=['projects/couple_remote_bag/heads']
import numpy as np, manifold3d as mf, seat
D='projects/couple_remote_bag/heads/a1/w/'; C=seat.cyl; h=2.2; short=C(seat.PD-.5,.25,0,seat.PD)+C(seat.PD,h-.24,.24)-seat.groove(h,False)      # seat up, as printed
def lay(n,m,x,y): b=m.bounding_box(); m=m.translate((x,y,-b[2])); assert len(m.decompose())==1; u=m.to_mesh(); np.savez(D+n+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=np.asarray(u.tri_verts).astype(np.int64),l=np.zeros(len(u.tri_verts),int)); print(n,[round(q,1) for q in m.bounding_box()])
for i,x in enumerate((-16,0,16)): lay(f'q_plug{i+1}',short,x,7)
for i,x in enumerate((-19.5,-6.5,6.5,19.5)): lay(f'q_disc{i+1}',seat.disc(),x,-8)
a=seat.plug().rotate((180,0,0)); slab=lambda m,z:m.slice(z).area(); print('track area as in the tested holder:',round(slab(a,-.3),2),round(slab(short,h-.3),2))
def man(p): z=np.load(p); return mf.Manifold(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32)))
for k in 'wm':                                     # does it go into the real head, seat at the planned height?
    x,y,zt,_=seat.SEATS[k]; hd=man(f'projects/couple_remote_bag/heads/w/{k}_head_u1.npz'); p=short.rotate((180,0,0)).translate((x,y,zt+seat.FREE+h)); print(k,'overlap on the way in',[round((hd^p.translate((0,0,-d))).volume(),3) for d in (0,.5,1,2,4,8)],'pushed 0.3 mm too deep it stops:',round((hd^p.translate((0,0,.3))).volume(),2)>0,'air',round(hd.min_gap(p,1),3))
