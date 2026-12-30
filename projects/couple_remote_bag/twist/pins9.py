"""pins9.py : HER neck piece, one part that fits the neck AS IT IS NOW (31 Dec 01:47 "Still don't fit"; photos from above: round plate gone, wall cut rough, glue bump in the middle).
Below: a plug (11.3 mm) that drops into the hole (11.6) and stands on its floor, a hollow for the glue bump, a deep slot for the rest of the old wall (up to 1.7 mm high, any shape), a thin skirt outside that hides the torn edge from the front.
Above: exactly the screw post of kit v8, same height as with the round plate, so her head pin and spring stay."""
import sys; sys.path[:0]=['projects/couple_remote_bag/twist']; import numpy as np,manifold3d as mf,pins8 as p; M=mf.Manifold; cyl=p.cyl
PLUG,HOL,HH,SI,SO,SLOT=11.3,7.4,1.0,13.8,14.7,1.8
def neck9():
    b=p.neck_pin('w')+p.cyl(13.4,1.9)                                             # groove of v8 closed
    b=b.translate((0,0,1.0))+cyl(13.4,1.02)+(cyl(SO,1.2,0)+cyl(13.3,1.2,1.19))+((cyl(SO,.4,.8)+cyl(SO,3.75,1.19,13.38))-cyl(13.2,9,2.3)-cyl(p.ROOMY,20,p.HN['w']+.99).translate((*(np.array(p.OFF['w'])+p.SH['w']),0)))    # 1 mm longer = the lost plate; skirt runs out into the neck like a natural neck
    r0,r1=PLUG/2,SI/2; m=(r0+r1)/2; w=(r1-r0)/2; prof=mf.CrossSection([[(r0,-1),(r1,-1),(r1,SLOT-w),(m+.05,SLOT),(m-.05,SLOT),(r0,SLOT-w)]])
    side=p.sector(-26,98,h=3.4,z=-.5)-(cyl(PLUG,1.5,-.5)+cyl(PLUG,2.5,.95,PLUG+5))   # behind and on her left the dress stands higher than the floor: no skirt there, a 45 deg cone instead
    return b-(M.revolve(prof,128)-p.sector(-26,98,h=9,z=-2))-cyl(HOL,HH+1,-1)-side
if __name__=='__main__':
    import seat,neck_ring as r; from touch_where_lib import man
    n=neck9(); print('pieces',len(n.decompose()),'box',[round(v,2) for v in n.bounding_box()],'v8 box',[round(v,2) for v in p.neck_pin('w').bounding_box()]); p.save('neck9',n); [print('foot on the plate at',z,'mm:',round(n.slice(z).area(),1),'mm2') for z in(.1,.9,1.1,1.7,1.9)]
    x,y,zt,sk=seat.SEATS['w']; a=n.translate((x,y,zt+.02)); body=man('w_body_u2') if False else None
    nk=man('w_neck')-cyl(40,40,zt+.9).translate((x,y,0)); print('in her neck, wall 0.9 mm high: overlap',round(p.vol(a,nk),3),'| wall 1.6 high',round(p.vol(a,man('w_neck')-cyl(40,40,zt+1.6).translate((x,y,0))),3),'| on its way in',[round(p.vol(a.translate((0,0,d)),nk),3) for d in(.5,1,3)])
    v=p.neck_pin('w').translate((0,0,1.0)).trim_by_plane((0,0,1),2.9); w=n.trim_by_plane((0,0,1),2.9); o=np.array(p.OFF['w'])+p.SH['w']; g=cyl(p.ROOMY-.02,9,3.45).translate((*o,0)); print('room round the spring the same as kit v8: difference mm3',round(((v^g)-w).volume()+((w^g)-v).volume(),3))
    print('post base over the floor',p.HN['w']+1.0,'v8 with plate',p.HN['w']+1.0)
