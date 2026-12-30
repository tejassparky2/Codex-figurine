"""her_pin.py sim | plate : head pin for HER OLD HEAD (owner 30 Dec ~19:10 "Both should swing like that video").  Her long hair puts the balance point 2.85 mm behind / left of the spring: on the soft spring she would hang back and lie on her body (8 deg of room there).
This pin stands 1.6 mm off the middle under the balance point and is tilted 4 / 7 / 10 deg (1 / 2 / 3 dots) against the bend of the spring, so she looks straight ahead at rest.  NOTCH in the foot = her FACE side.  Foot: flat middle 7.2 mm wide, groove round it for the end of the old wire."""
import sys,math; A=sys.argv[1:]; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; import numpy as np,manifold3d as mf,twist as t,pins as p,seat; M,cyl,vol=t.M,t.cyl,t.vol
EX=.6; E=1.6; U=np.array([-.53,.85]); BA=p.BASE+EX; WED={1:4.,2:7.,3:10.}                  # U = direction of the balance point in the head (x right, y back)
def her(w,dots,wed):
    e=E*U*[1,-1]; ax=np.array([-U[1],-U[0],0.]); R=mf.Manifold; tl=lambda m:m.translate((0,0,-BA)).transform((lambda a,k:(lambda K:np.c_[np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K,[0,0,BA]])(np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]])))(math.radians(wed),ax))
    pin=cyl(w,p.GRIP+.4,BA-.4)+cyl(w,.25,BA+p.GRIP-.001,w+p.LIP)+cyl(w+p.LIP,.68,BA+p.GRIP+.248,w-.9); hole=cyl(p.TAIL,9,BA-1.7).translate((3.62*math.cos(math.radians(20)),3.62*math.sin(math.radians(20)),0))^cyl(20,1.72,BA-1.7)
    foot=M.batch_hull([cyl(11.3,1.).translate((-e[0],-e[1],0)),tl(cyl(9.2,.05,BA-.05))]); q=foot+tl(pin); q=q-tl(hole)
    q=q-(cyl(20,t.REL+1,-1)-cyl(7.2,9,-4)).translate((-e[0],-e[1],0)).trim_by_plane((0,0,-1),-t.REL)
    q=q-M.cube((1.3,3,9)).translate((-e[0]-.65,-e[1]+5.65-1.,-1))                    # notch: face side (front of the head = -y there = +y here)
    for i in range(dots): q=q-tl(cyl(1.,2,BA+p.GRIP+.45).translate((1.5*math.cos(2.1*i),1.5*math.sin(2.1*i),0)))
    return q,e
if __name__=='__main__':
    for d,w in WED.items():
        q,e=her(6.7,d,w); print(d,'dots',w,'deg: pieces',len(q.decompose()),'box',[round(v,2) for v in q.bounding_box()],'flat foot mm2',round(q.slice(.05).area(),1),'thinnest foot',round(BA-4.6*math.sin(math.radians(w)),2))
if __name__=='__main__' and 'sim' in A:
    import wedge as g; g.LP=BA+1.4; g.HCM=-8.+g.LP
    for d,w in WED.items(): print(d,'dots: she stands off upright (deg, + = back)',{f'{N} rings {x*1e3:.2f}':round(g.rest(x,N,w,E)[0],1) for N in(5.5,6,7) for x in(.44e-3,.46e-3,.48e-3)},'| spring top moved mm',round(g.rest(.46e-3,6,w,E)[1],1))
    import neck_ring as r; from touch_where_lib import *; from concurrent.futures import ThreadPoolExecutor
    x,y,zt,_=seat.SEATS['w']; pl=zt+1; up=p.UP+EX; b=(B['w']+r.cutneck(N['w'],x,y,zt)+r.ring().translate((x,y,pl))).simplify(.04); s=g.rest(.46e-3,6,7.,E)[1]; H=(s+g.LP*math.sin(math.radians(7))-E)*U; h=HD['w'].translate((H[0],H[1],up)).simplify(.04); b.volume(); h.volume(); pv=np.array([x,y,pl+p.BASE+p.GRIP+p.MOVE/2]); print('head moved',H.round(2),'mm and',round(up,1),'mm up; at rest: overlap',round((h^b).volume(),3))
    q,e=her(6.9,2,7.); pq=q.rotate((180,0,0)).translate((x+E*U[0],y+E*U[1],zt+seat.FREE-1-.03)); hd=HD['w']+seat.plug(x,y,zt); print('pin in her head: overlap on the way in',round(max(vol(pq.translate((0,0,-d)),hd) for d in(0,1,2,4,8,14)),3),'| flat on the old plate mm2',round(((q.slice(.05).translate(tuple(e)))^seat.disc().slice(.5)).area(),1))
    D8={'front':(1,0,0),'back':(-1,0,0),'left':(0,-1,0),'right':(0,1,0),'front left':(.7,-.7,0),'front right':(.7,.7,0),'back left':(-.7,-.7,0),'back right':(-.7,.7,0)}
    def f(z): return z[0],next((a-1 for a in range(4,24) if (h.transform((lambda R:np.c_[R,pv-R@pv])(rot(a,z[1])))^b).volume()>.05),23)
    with ThreadPoolExecutor(6) as ex: print('free lean from rest',dict(ex.map(f,D8.items())))
