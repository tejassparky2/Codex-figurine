# head socket: only its foot (lowest 0.5 mm) is judged, the undersides of the lips and of the wire pocket face the same way but are not glue faces
import sys; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; import numpy as np,manifold3d as mf,seat,twist as t
man=lambda n:(lambda z:t.M(mf.Mesh(z['v'].astype('f4'),z['f'].astype('u4'))))(np.load(f'projects/couple_remote_bag/heads/w/{n}.npz')); x,y,zt,sk=seat.SEATS['m']; up=zt+seat.FREE-1+t.UP
P=dict(neck=man('m_neck'),disc_n=seat.disc().translate((x,y,zt)),sock_n=t.socket(11.3).translate((x,y,zt+1.02)),head=man('m_head_u1').translate((0,0,t.UP)),hold_h=seat.plug(x,y,zt).translate((0,0,t.UP)),disc_h=seat.disc().rotate((180,0,0)).translate((x,y,up+1)),sock_h=(t.socket(13.,True,0.,t.EHIM)^t.cyl(30,.38)).rotate((180,0,0)).translate((x+t.EHIM[0],y-t.EHIM[1],up-.02)),holder=t.holder(6.45,2,.48).translate((60,0,0)),lock=t.lock().translate((60,0,t.FH+.48+.02)))
for k,m in P.items(): t.save('g_'+k,m)
import pins as p      # the same places with the pins (foot only, lowest 0.38 mm of the head pin)
up2=zt+seat.FREE-1+p.UP; Q=dict(pin_n=(p.pin(6.7)^t.cyl(30,.5)).translate((x,y,zt+1.02)),headp=man('m_head_u1').translate((0,0,p.UP)),disc_hp=seat.disc().rotate((180,0,0)).translate((x,y,up2+1)),pin_h=(p.pin(6.7,0,t.EHIM)^t.cyl(30,.38)).rotate((180,0,0)).translate((x+t.EHIM[0],y-t.EHIM[1],up2-.02)))
for k,m in Q.items(): t.save('g_'+k,m)
