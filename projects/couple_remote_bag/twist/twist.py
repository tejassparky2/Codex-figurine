"""twist.py : the owner's idea of 30 Dec 2026 ("like cap of bottle ... 2 holder holds spring and they screw and lock only 1 correct way on both neck and head"): twist lock for a wobble head.
SOCKET (glued flat on the old lock disc in neck / head, or printed into a new head): ring with 3 inward lips (45 deg under, prints without support), spaced 100 / 130 / 130 deg = goes in ONE way.  HOLDER: flange with 3 matching gaps + post for the spring.  Push in, turn 40 deg to the stop.
JIG: holds both holders level and at the right distance while the spring is glued.
twist.py sim = way in, one way only, turn, stop, holds a pull, fits neck and head ; twist.py plate = bodies for the A1"""
import sys,math; sys.path[:0]=['projects/couple_remote_bag/heads']; import numpy as np,manifold3d as mf,seat
M=mf.Manifold; mf.set_circular_segments(128); W='projects/couple_remote_bag/twist/w/'
cyl=lambda d,h,z=0.,d2=None:M.cylinder(h,d/2,(d if d2 is None else d2)/2).translate((0,0,z))
CEN=(0.,100.,230.); LIP,GAPA,STOP=18.,4.,6.                       # half width of a lip, air each side of it, width of the stop (behind lip 0)
RL,RW=4.2,4.95                                                     # lips reach in to RL, inner wall RW
FL,FH=9.55,1.2                                                     # flange: width, height
PIT,TIGHT=.0075,34.                                                 # thread: rise per degree; tight after this many degrees (drawn size), the stop comes at 40
REL,FLOOR,AIR=.9,.55,.12                                           # room under the floor for the old wire end, floor, air over the flange
TURN=2*LIP+GAPA; UP=2.5                                            # turn to the stop; the head stands this much higher than before
def sector(a0,a1,r=20.,h=20.,z=-5.): q=np.radians(np.linspace(a0,a1,max(3,int((a1-a0)/4)))); return M.extrude(mf.CrossSection([[(0,0)]+[(r*math.cos(t),r*math.sin(t)) for t in q]]),h).translate((0,0,z))
SEAT=REL+FLOOR; ZR=lambda t:.25-PIT*t; ZL=lambda t:ZR(t-TIGHT)-(RW-FL/2)          # height of the 45 deg faces at the rim / at the wall; t = angle from the middle of the lip or gap
SPR={1:('thin',6.2,.48),2:('thin',6.45,.48),3:('thin',6.65,.48)}      # dots: post width for the thin kit spring (label 8 x 28.5; on his tape 30 Dec, two photos: 7.2-7.7 mm wide, wire about 0.46: inside about 6.6), post height
POSTS=(1,1,2,2,2,2,3,3)
EHIM=(1.2,-1.0)                                                      # his balance point is 1.5 right, 1.2 back of the old holder: lock axis moved there (socket frame, upside down in the head)
def socket(od,rel=True,loose=0.,e=None):                                            # stands on its floor, opening up
    z=SEAT; top=z+FH+.95; RW,RL=globals()['RW']+loose,globals()['RL']+loose*.5; s=(M.batch_hull([M.cylinder(.4,5.7).translate((-e[0],-e[1],0)),cyl(od,.1,1.36)])+cyl(od,top-1.36,1.36) if e else cyl(od,top) if od<12 or not rel else cyl(11.4,1.56,0,od)+cyl(od,top-1.55,1.55))-cyl(2*RW,9,z)      # head: foot only as wide as the old disc, so the whole foot touches
    for c in CEN:
        for t in np.arange(-LIP,LIP,3.): h=z+ZL(t+1.5); s=s+((cyl(2*RW+.02,top-h,h)-cyl(2*RW,RW-RL,h-.001,2*RL)-cyl(2*RL,9,z))^sector(c+t,c+t+3.01))
    s=s+((cyl(2*RW+.02,top-z,z)-cyl(2*RL,9,z-1))^sector(CEN[0]+LIP-.01,CEN[0]+LIP+STOP)); s=s-cyl(2*RL,.45,top-.44,2*RL+.9)
    if rel: s=s-((cyl(20,REL+1,-1)-cyl(6.6,9,-4))^sector(100,250)).translate((-e[0],-e[1],0) if e else (0,0,0))-(cyl(1.3,9,z+.6).translate((od/2*e[0]/math.hypot(*e),od/2*e[1]/math.hypot(*e),0)) if e else M())              # pocket for the end of the old wire, open to the side
    return s
def holder(post,n=0,ph=None):                                               # flange down, post up; n dots under the flange = size
    h=cyl(2*RL-.35,FH); e=[(c-LIP-GAPA,c+LIP+GAPA+(STOP+1 if i==0 else 0)) for i,c in enumerate(CEN)]
    for i,c in enumerate(CEN):
        a1=e[i][0]; a0=e[i-1][1]-(360 if i==0 else 0); k=int(math.ceil((a1-a0)/3)); st=(a1-a0)/k
        for j in range(k): t=a0+j*st; zr=min(ZR(max(t+st/2-c,-62)),.72); h=h+(((cyl(FL,zr)+cyl(FL,.8,zr-.001,FL-1.6))^cyl(20,FH))^sector(t,t+st+.01))
    h=h+cyl(post,(ph or POST)+.01,FH-.01)
    for i in range(n): h=h-cyl(.9,.6,-.1).translate((2.35*math.cos(math.radians(150+45*i)),2.35*math.sin(math.radians(150+45*i)),0))
    return h
POST,LD=.62,.8                                                       # post a little lower than the wire is thick (0.66-0.73): the lock disc presses the ring down; lock disc thickness
def lock(): return cyl(8.3,LD)-(sector(-55,55)-cyl(5.7,9,-4))        # slides in over the last ring, glued flat on the post; gap of 110 deg for the rising wire (same way as the discs he already used)
DIST=18.3+UP-2*SEAT                                                 # flange bottom to flange bottom when the head is on (old disc faces are 18.3 mm apart in the plan)
FREE=DIST-2*(FH+.7+LD)                                                # spring that can move
def jig():
    b=lambda x,y,z,cx=0.,cy=0.,cz=0.:M.cube((x,y,z)).translate((cx-x/2,cy-y/2,cz)); base=b(40,16,SEAT)-cyl(14,9,-1)+socket(14.5,False); pl=0.
    H=2*SEAT+DIST; c=M()
    for s in(-1,1): c=c+b(6,8,H-SEAT,s*15,0,0)+b(3.6,5.6,SEAT+2.2,s*15,0,H-SEAT-.01)
    top=b(40,16,SEAT)-cyl(14,9,-1)+socket(14.5,False)
    for s in(-1,1): top=top-b(3.6+.36,5.6+.36,9,s*15,0,-1)
    return base+c,top
rz=lambda m,a:m.rotate((0,0,a)); vol=lambda a,b:(a^b).volume()
def sim():
    N,Hs=socket(11.3),socket(13.,True,0.,EHIM); h=holder(6.4); print('lock disc on the post mm2:',round((lock().slice(.1)^holder(6.4).slice(FH+.3)).area(),1)); print(f'socket {N.bounding_box()[5]:.2f} mm high, seat {SEAT:.2f}, holder {h.bounding_box()[5]:.2f}, free spring {FREE:.1f} mm, holders {DIST:.1f} mm apart, turn {TURN:.0f} deg'); assert len(N.decompose())==len(Hs.decompose())==len(h.decompose())==1
    on=h.translate((0,0,SEAT+.02)); print('way in, biggest overlap mm3:',round(max(vol(on.translate((0,0,d)),N) for d in np.arange(0,5,.25)),4))
    ok=[a for a in range(0,360,2) if max(vol(rz(on,a).translate((0,0,d)),N) for d in(.3,.8,1.4))<.02]; print('goes in only at these angles:',ok)
    print('turning: overlap',[(a,round(vol(rz(on,a),N),3)) for a in list(range(0,29,7))+[32,34,36,38,40,42,46]])
    L=rz(on.translate((0,0,-.02)),TIGHT-1); print('locked, pulled up mm -> overlap mm3 (more = it holds):',[(d,round(vol(L.translate((0,0,d)),N),2)) for d in(.05,.1,.15,.2,.3,.5)],'| tilted 3 deg',round(vol(L.translate((0,0,-SEAT)).rotate((3,0,0)).translate((0,0,SEAT+.1)),N),2))
    man=lambda n:(lambda z:M(mf.Mesh(z['v'].astype('f4'),z['f'].astype('u4'))))(np.load(f'projects/couple_remote_bag/heads/w/{n}.npz'))
    for k,nm in(('m','HIM'),('w','HER')):
        x,y,zt,sk=seat.SEATS[k]; nk,hd=man(k+'_neck'),man(k+'_head_u1').translate((0,0,UP)); dn=zt+1; up=zt+seat.FREE-1+UP; old=seat.disc().translate((x,y,zt)); a=N.translate((x,y,dn+.03)); q=Hs.rotate((180,0,0)).translate((x+EHIM[0],y-EHIM[1],up-.03)); hold=(seat.plug(x,y,zt)).translate((0,0,UP)); odh=seat.disc().rotate((180,0,0)).translate((x,y,up+1))
        print(nm,'neck socket in the neck: overlap',round(max(vol(a.translate((0,0,d)),nk) for d in(0,1,3,6)),3),'rim of the neck stands',round(zt+sk-dn,1),'mm over the old disc | head socket in the head:',round(max(vol(q.translate((0,0,-d)),hd+hold) for d in(0,2,5,10,20)),3),'| glue face on the old disc mm2: neck',round((a.translate((0,0,-.05))^old).volume()/.02 if False else (N.slice(.02)^old.slice(zt+.9).translate((-x,-y))).area()),'head',round((Hs.slice(.02).translate(EHIM)^seat.disc().slice(.5)).area()))
def save(n,m): u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); np.savez(W+n+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=f,l=np.zeros(len(f),int))
if __name__=='__main__':
    if 'sim' in sys.argv: sim()
    if 'jig' in sys.argv:
        b,t=jig(); H=2*SEAT+DIST; T=t.rotate((180,0,0)).translate((0,0,H)); h=holder(6.4); lo=rz(h,33).translate((0,0,SEAT+.01)); hi=rz(h,33).rotate((180,0,0)).translate((0,0,H-SEAT-.01)); print('jig: plate on the columns overlap',round(vol(T,b),3),'way down',round(max(vol(T.translate((0,0,d)),b) for d in(.5,1.5,3)),3),'| holders in it',round(vol(lo,b),3),round(vol(hi,T),3),'| between the plates',round(H-2*SEAT,1),'mm | posts',round(hi.bounding_box()[2]-lo.bounding_box()[5],1),'mm apart')
    if 'plate' in sys.argv:
        b,t=jig(); P=[b.translate((0,-22,0)),t.translate((0,-2,0))]
        for i,x in enumerate((-22,-7)): P.append(socket(11.3 if i==0 else 11.3,True,.1*i).translate((x,16,0)))
        for i,x in enumerate((9,26)): P.append(socket(13.,True,.1*i,EHIM).translate((x,16,0)))
        for q in((41,-27),(41,-17),(41,-7),(41,3),(29.5,44.5),(42,31)): P.append(lock().translate(q+(0,)))      # 30 Dec: 6 instead of 8, room for her two neck rings (neck_ring.py)
        for i,q in enumerate(POSTS): P.append(holder(SPR[q][1],q,SPR[q][2]).translate((-26+i%4*10.6,31+i//4*11,0)))
        m=M.compose(P); print('pieces',len(m.decompose()),'box',[round(v,1) for v in m.bounding_box()],'volume cm3',round(m.volume()/1000,1)); save('plate',m)
        for n,q in(('neck_socket',socket(11.3)),('head_socket',socket(13.,True,0.,EHIM)),('holder',holder(6.4)),('lock',lock()),('jig_base',b),('jig_top',t)): save(n,q)
