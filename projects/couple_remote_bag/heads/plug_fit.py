"""plug_fit.py : do the printed head holders and necks go into the real heads and bodies?  Air on every side, how deep, does the way in stay free, how much glue area"""
import sys, math, numpy as np, manifold3d as mf; sys.path[:0]=['projects/couple_remote_bag/heads']; import seat
D='projects/couple_remote_bag/heads/w/'
def man(p): z=np.load(p); return mf.Manifold(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32)))
for k,n in (('w','HER'),('m','HIS')):
    x,y,zt,s=seat.SEATS[k]; h=man(D+k+'_head.npz'); b=man(D+k+'_body.npz'); p=seat.plug(x,y,zt); q=man(D+k+'_neck.npz')
    way=[round((h^p.translate((0,0,-d))).volume(),3) for d in (0,1,2,3,5,8,12)]; wide=[(h^seat.plug(x,y,zt).translate((dx,dy,0))).volume()>.02 for dx,dy in ((.12,0),(-.12,0),(0,.12),(0,-.12),(.19,0),(-.19,0),(0,.19),(0,-.19))]
    wn=[round((b^q.translate((0,0,d))).volume(),3) for d in (0,2,5,8,11)]; print(n,'holder in head: overlap on the way in',way,'| moves 0.12:',not any(wide[:4]),'0.19 blocked:',all(wide[4:]),'| neck in body: overlap',wn,'air',round(b.min_gap(q,1),3))
print('glue wall of the holder',round(math.pi*seat.PD*(seat.PLUG-1.5)),'mm2 + cone; hole',seat.PD+2*seat.GAP)
