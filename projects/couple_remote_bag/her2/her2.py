"""her2.py : HER once more, made for a wobble head from the start (owner 31 Dec 01:55 "let's reprint her").
Neck and body are ONE piece, a square hole in the neck, a square hole in the head, one block between (MakerWorld way, same block as the car man: 7 x 5 x 7 mm ends, 24 mm of spring): printed folded spring, or pins for a metal spring.  No cutting, no glue needed for the test.
heads/w/w_head_u1.npz + w_body_u2.npz (the printed, approved paint) -> her2/w/head.npz, body.npz"""
import sys; sys.path[:0]=['scripts','scripts/auto','projects/couple_remote_bag/heads']; import numpy as np,manifold3d as mf,json,os,seat; from paint_bool import Paint,biggest
D='projects/couple_remote_bag/heads/w/'; O='projects/couple_remote_bag/her2/w/'; M=mf.Manifold; mf.set_circular_segments(96); e=os.environ.get
CX,CY,ZN=-21.,1.2,80.; GAP=24.; ZT=ZN+GAP; OX,OY=float(e('OX','-.9')),float(e('OY','.7')); HX,HY,HB=3.625,2.625,7.3; TX,TY=float(e('TX','0')),float(e('TY','0'))   # hole beside the neck axis; tilt of the head hole (deg)
cyl=lambda d,h,z,d2=None:M.cylinder(h,d/2,(d if d2 is None else d2)/2).translate((0,0,z)); bx=lambda x,y,z0,z1,x1=None,y1=None:M.hull_points([(s*a,t*b,z) for a,b,z in((x,y,z0),(x if x1 is None else x1,y if y1 is None else y1,z1)) for s in(-1,1) for t in(-1,1)])
def well(): return cyl(17.,9.2,ZN+6.8)+cyl(17.,3.6,ZN+15.99,13.6)+cyl(13.6,ZT-1.4-(ZN+19.5),ZN+19.5)+bx(4.9,4.0,ZT-3.2,ZT+.35,HX-.05,HY-.05)                    # room round the folds; cone roofs, nothing to support inside
def hole(): return (bx(HX,HY,ZT-1,ZT+HB)+bx(HX,HY,ZT+HB-.01,ZT+HB+2.2,.6,.4)).translate((0,0,-ZT)).rotate((TY,TX,0)).translate((0,0,ZT))
if __name__=='__main__':
    z=np.load(D+'w_head_u1.npz'); P=Paint(); h=P.add(z['v'],z['f'],z['l']); c=(CX+OX,CY+OY,0)
    fill=cyl(18.,ZT-(ZN+13),ZN+13).translate((CX+OX/2,CY+OY/2,0)); out=[q for q in (fill-h).decompose()]; print('the fill closes the old holes only: pieces outside',[ (round(q.volume(),1),[round(v,1) for v in q.bounding_box()]) for q in sorted(out,key=lambda q:-q.volume())[:3]])
    head=biggest((h+P.solid(fill,1))-P.solid(well().translate(c)+hole().translate(c),1)); v,f,l,new=P.out(head); np.savez(O+'head.npz',v=v,f=f,l=l,new=new); print('head cm3',round(head.volume()/1000,2),'colours',np.unique(l,return_counts=True))
    z=np.load(D+'w_body_u2.npz'); Q=Paint(); b=Q.add(z['v'],z['f'],z['l']); nk=seat.neck_shape('w',.17).trim_by_plane((0,0,-1),-74.6)+seat.neck_shape('w',0.); sq=(bx(HX,HY,ZN-HB,ZN+1)+bx(HX,HY,ZN-.5,ZN+.01,HX+.5,HY+.5)+bx(.6,.4,ZN-HB-2.2,ZN-HB+.01,HX,HY)).translate(c)
    body=biggest((b+Q.solid(nk,0))-Q.solid(sq,0)); v,f,l,new=Q.out(body); np.savez(O+'body.npz',v=v,f=f,l=l,new=new); print('body cm3',round(body.volume()/1000,2),'z',v[:,2].min().round(2),v[:,2].max().round(2),'colours',np.unique(l,return_counts=True))
