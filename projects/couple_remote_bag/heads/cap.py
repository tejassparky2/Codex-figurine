"""cap.py : owner 30 Dec ~14:57 "Head not getting glued tried many" -> the hole in the head has a CONE roof (prints without support), the spare holders are flat on top: they touch the head only along a thin edge and glue on their top touches nothing.
Cone caps: glued on the holder on the table (flat on flat), then the cone sits in the cone.  Measured in the real heads -> heads/a1/w/cap.npz (4 pieces) + section numbers."""
import sys; sys.path[:0]=['projects/couple_remote_bag/heads']
import numpy as np, manifold3d as mf, seat
D='projects/couple_remote_bag/heads/'; M=mf.Manifold; man=lambda p:(lambda z:M(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32))))(np.load(p)); H=2.2
cap=M.cylinder(.25,6.0,6.25,96)+M.cylinder(5.15,6.25,1.1,96).translate((0,0,.24))
for k in 'wm':
    x,y,zt,_=seat.SEATS[k]; hd=man(D+f'w/{k}_head_u1.npz'); c=zt+seat.FREE; near=hd^M.cube((26,26,60)).translate((x-13,y-13,c-32)); hold=seat.cyl(seat.PD-.5,.25,0,seat.PD)+seat.cyl(seat.PD,H-.25,.24); hold=hold.rotate((180,0,0)).translate((x,y,c+H))
    r=[(round(h,1),round(2*np.sqrt(max((mf.CrossSection.circle(9)-near.slice(c+h).translate((-x,-y))).area(),0)/np.pi),2)) for h in (-14,-10,-6,-3,-1,.5,1.5,2.5,3.5,4.5,5.5,6.5,7.4,8)]
    b=near.bounding_box(); print(k,'hole: height above the holder seat -> width',r,'| lowest point of the head there %.1f mm under the seat'%(c-b[2]))
    up=next((d for d in np.arange(0,1.5,.02) if (hold.translate((0,0,d))^near).volume()>.01),None); print('   flat holder stops %.2f mm above the planned place; touching area when pushed 0.1 mm further: %.1f mm2'%(up or 0,(hold.translate((0,0,(up or 0)+.1))^near).volume()/.1))
    q=cap.translate((x,y,c+H)); up2=next((d for d in np.arange(-1.5,1.5,.02) if ((hold+q).translate((0,0,d))^near).volume()>.01),None); t=(hold+q).translate((0,0,up2)); a=((hold+q).translate((0,0,up2+.12))^near).volume()/.12*np.sqrt(2)
    print('   with the cone cap it stops at %+.2f mm; cone face to the head about %.0f mm2 at a gap under 0.12 mm, free on the way in: %s'%(up2,a,max((t.translate((0,0,-s))^near).volume() for s in (.5,1,2,4,8,12,16))<.02))
L=[cap.translate((x,y,0)) for x in (-8,8) for y in (-8,8)]; m=M.compose(L); u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); np.savez(D+'a1/w/cap.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=f,l=np.zeros(len(f),int)); print('cap',[round(q,2) for q in cap.bounding_box()],'%.2f cm3'%(cap.volume()/1000))
