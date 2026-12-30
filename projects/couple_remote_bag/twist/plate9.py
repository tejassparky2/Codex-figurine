import sys; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; import numpy as np,manifold3d as mf,pins9 as q,pins8 as p,seat; from touch_where_lib import man,B
n=q.neck9(); p.save('plate9',mf.Manifold.compose([n.translate((-10,0,0)),n.translate((10,0,0))])); x,y,zt,_=seat.SEATS['w']; a=n.translate((x,y,zt+.02)); print('skirt against her dress and shoulders, overlap mm3',round(p.vol(a,B['w']),3),'| nearest',round(a.min_gap(B['w'],5.),2),'mm')
nk=man('w_neck')-p.cyl(40,40,zt+.9).translate((x,y,0)); p.save('g9_neck',nk); p.save('g9_piece',a)
