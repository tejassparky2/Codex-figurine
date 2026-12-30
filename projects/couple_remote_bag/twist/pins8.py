"""pins8.py : SCREW PINS (kit v8, 30 Dec 2026 ~21:00, owner: "Make sure everything prints perfectly glues perfectly and swings good" + "make everything fit and easy assembly and effective").
Why new: v7 printed 50-127 mm of line per pin in the air over the pocket for the old wire (seen in its print lines); its spring stood beside the TRUE balance point (weigh.py); 25 pieces, 3 sizes.
Now per head 2 parts: NECK PIN + HEAD PIN.  The spring is SCREWED on like a bottle cap: its last 2 rings turn in under a lip (lip has a gap of 140 deg, the wire passes there), one size fits rings of 6.3-6.9 mm inside, holds without glue = everything can be tried dry.
Both posts stand right under the true balance point, so the head hangs straight whatever the spring; NOTCH = FRONT on every part.  Underside: groove with a steep roof for the stub of the old wire, nothing hangs in the air."""
import sys,math; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; import numpy as np,manifold3d as mf,seat
M=mf.Manifold; mf.set_circular_segments(128); W='projects/couple_remote_bag/twist/w/'
cyl=lambda d,h,z=0.,d2=None:M.cylinder(h,d/2,(d if d2 is None else d2)/2).translate((0,0,z)); vol=lambda a,b:(a^b).volume(); qz=lambda h:.2+.16*round((h-.2)/.16)
CORE,LIPD,H0,CONE,FLAT,GAP=6.2,7.5,.80,.64,.16,140.; POST=H0+CONE+FLAT; RINGS=.92                       # post: free height for two rings, 45 deg lip, flat top
OFF={'w':(-1.74,1.49),'m':(1.38,.56)}                                   # true balance point beside the hole middle of the head (rest8.py)
SH={'w':(-.2,.5),'m':(0.,0.)}                                             # head over the neck, moved by this much (scan8.py)
CYL=float(__import__('os').environ.get('CYL','3.9')); RIM,RTOP,ROOMY=qz(float(__import__("os").environ.get("RIM","4.9"))),float(__import__("os").environ.get("RTOP","12")),10.2
HN={'w':qz(2.44),'m':qz(2.6)}; BHK={'w':qz(2.6),'m':qz(2.28)}; LOPEN=12.7; FD={'w':13.4,'m':11.15}
def sector(a0,a1,r=20.,h=20.,z=-5.): q=np.radians(np.linspace(a0,a1,max(3,int((a1-a0)/4)))); return M.extrude(mf.CrossSection([[(0,0)]+[(r*math.cos(t),r*math.sin(t)) for t in q]]),h).translate((0,0,z))
def post(z,gap=90.): return cyl(CORE,POST+.02,z-.02)+((cyl(CORE,CONE,z+H0,LIPD)+cyl(LIPD,FLAT,z+H0+CONE-.001))-sector(gap-GAP/2,gap+GAP/2,h=30))
def groove(): r0,r1=3.95,4.95; m=(r0+r1)/2; w=(r1-r0)/2; prof=mf.CrossSection([[(r0,-1),(r1,-1),(r1,.45),(m+.06,.45+(w-.06)*1.78),(m-.06,.45+(w-.06)*1.78),(r0,.45)]]); return M.revolve(prof,128)
def foot(o,H,spokes):                                                       # core under the post + thin ring round it on short bridges 1 mm up: the stub of the old wire stands free in the slot between (1 mm on the side of the post, any height on the other side)
    a=math.hypot(*o)+.15; zc=max(.2,min(1.3,H-.33-a/1.8)); c=cyl(7.9,zc+.05)+M.batch_hull([cyl(7.9,.05,zc),cyl(8.2,.33,H-.33).translate((*o,0))]); return c+(cyl(11.15,1.8)-cyl(9.9,9,-1))+((cyl(10.2,.84,.96)-cyl(7.,9,-1))^sum((sector(q-w/2,q+w/2) for q,w in spokes),M()))
def neck_pin(k):                                                          # as it stands in the neck: front = -y
    o=np.array(OFF[k])+SH[k]; z=HN[k]; d=FD[k]; top=cyl(8.2,.33,z-.33).translate((*o,0))
    if k=='m': return foot(o,z,((90,18),(-30,18),(210,18)))+post(z).translate((*o,0))-M.cube((1.6,3,9)).translate((-.8,-6.4,-1))
    b=M.batch_hull([cyl(d,min(1.8,z-.33)),top])+cyl(d,z)+(cyl(d,CYL-z+.02,z-.02)+cyl(d,RIM-CYL,CYL-.01,RTOP)-cyl(ROOMY,20,HN[k]-.01).translate((*o,0)))          # her new neck, flat below (a step there printed in the air: new_islands.py), so the old wall is cut a little lower than the round plate; front half stands up as a rim and hides the spring
    b=b+post(z).translate((*o,0))-groove(); f=d/2 if k=='m' else None
    n=M.cube((1.4,2.2,9)).translate((-.7,-d/2-1.2,-1)) if k=='m' else M.cube((1.3,2.6,9)).translate((-.65,-5.5,RIM-.48)); return b-n                    # line on top of her neck = front, hidden under the chin
def head_pin(k):                                                          # printed foot down; front of the head = +y here
    o=np.array(OFF[k])*[1,-1]; H=BHK[k]; E=((90,28),(210,16),(330,16)); b=foot(o,H,E)+((cyl(14.7,1.1)-cyl(10.6,9,-1))^sum((sector(q-w/2,q+w/2) for q,w in E),M()))      # three ears centre it in the hole; the wide one with the notch = front
    b=b+post(H).translate((*o,0))-M.cube((1.4,2.2,9)).translate((-.7,5.75,-1))
    if k=='m': b=b-cyl(1.4,1.,H+POST-.6).translate((*o,0))                          # dot in the end of the post = HIM, no dot = her
    return b
def gauge(L=15.5): return M.cube((L+8,17,2.4))-M.cube((L,9,9)).translate((4,4,-1))                          # the whole spring just fits in the window
def save(n,m): u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); np.savez(W+n+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=f,l=np.zeros(len(f),int))
if __name__=='__main__':
    for k in 'wm':
        for n,q in(('neck pin',neck_pin(k)),('head pin',head_pin(k))): s=q.slice(.1); print(k,n,'pieces',len(q.decompose()),'box',[round(v,2) for v in q.bounding_box()],'foot mm2',round(s.area(),1),'on the old plate mm2',round((s^seat.disc().slice(.5)).area(),1))
