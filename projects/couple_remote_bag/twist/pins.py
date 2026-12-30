"""pins.py sim | plate : the way of the clay maker (YouTube Short 2EohKLq6-_c, owner 30 Dec "See how he attached the spring"): a pin stands up in the neck, the spring hangs in the hollow head, its last rings are pushed over the pin.
Ours: a printed pin glued flat in the neck and in the head; 3 tight rings of the thin spring (inside about 6.6 mm) sit on each pin under a small lip; the middle rings are open.  The tight rings on the straight pin keep the spring upright by themselves."""
import sys,math; A=sys.argv[1:]; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; import numpy as np,manifold3d as mf,twist as t,seat; M,cyl,vol=t.M,t.cyl,t.vol
LIP=.5; TAIL=1.1      # lip over the rings (0.25 mm all round), hole for the bent end of the wire
BASE=t.REL+.6; GRIP=1.95; UP=1.5; WID={1:6.5,2:6.7,3:6.9}; MOVE=18.3-2*(BASE+3*.46)+UP                       # MOVE = open part of the spring in mm
def pin(w,dots=0,e=(0.,0.)):                              # stands on its foot; e = pin beside the middle of the foot (his head)
    f=M.batch_hull([M.cylinder(.4,5.65).translate((-e[0],-e[1],0)),M.cylinder(.1,min(5.65,5.65)).translate((-e[0]*.5,-e[1]*.5,BASE-.1))])+cyl(9.4,BASE); p=f+cyl(w,GRIP+.01,BASE-.01)+cyl(w,.25,BASE+GRIP-.001,w+LIP)+cyl(w+LIP,.68,BASE+GRIP+.248,w-.9)
    p=p-((cyl(20,t.REL+1,-1)-cyl(6.6,9,-4))^t.sector(100,250)).translate((-e[0],-e[1],0))
    p=p-cyl(TAIL,BASE+4,-4).translate((3.62*math.cos(math.radians(20)),3.62*math.sin(math.radians(20)),0))                  # wire end bent down goes in here: the rings can not turn or slide off
    for i in range(dots): p=p-cyl(1.,2,BASE+GRIP+.45).translate((1.5*math.cos(2.1*i),1.5*math.sin(2.1*i),0))
    return p
if __name__=='__main__' and 'sim' in A:
    man=lambda n:(lambda z:M(mf.Mesh(z['v'].astype('f4'),z['f'].astype('u4'))))(np.load(f'projects/couple_remote_bag/heads/w/{n}.npz')); print('open part of the spring %.1f mm, pin %.1f mm high'%(MOVE,pin(6.7).bounding_box()[5]),'pieces',len(pin(6.7,2).decompose()),len(pin(6.7,2,t.EHIM).decompose()))
    for k,nm in(('m','HIM'),('w','HER')):
        x,y,zt,sk=seat.SEATS[k]; nk=man(k+'_neck'); hd=man(k+'_head_u1').translate((0,0,UP))+seat.plug(x,y,zt).translate((0,0,UP)); e=t.EHIM if k=='m' else (0.,0.); a=pin(6.9).translate((x,y,zt+1.03)); q=pin(6.9,0,e).rotate((180,0,0)).translate((x+e[0],y-e[1],zt+seat.FREE-1+UP-.03)); spr=cyl(7.7,MOVE+2*GRIP).translate((x,y,zt+1+BASE)); print(nm,'pin in the neck',round(max(vol(a.translate((0,0,d)),nk) for d in(0,1,3,6)),3),'| in the head',round(max(vol(q.translate((0,0,-d)),hd) for d in(0,2,6,12,20)),3),'| spring in the neck',round(vol(spr,nk),3),'| foot on the old plate mm2',round((pin(6.7,0,e).slice(.02).translate(e)^seat.disc().slice(.5)).area()))
if __name__=='__main__' and 'plate' in A:
    P=[]
    for i,(w,e) in enumerate([(q,e) for e in((0.,0.),t.EHIM) for q in(1,2,3)]): P.append(pin(WID[w],w,e).translate(((-26.4,-23.5),(-26.4,-11),(-26.4,2),(18.5,31),(31,31),(18.5,42.6))[i]+(0,)))
    t.save('pins',M.compose(P)); t.save('pin_neck',pin(WID[2],2)); t.save('pin_head',pin(WID[2],2,t.EHIM)); b=M.compose(P).bounding_box(); print('pins',len(P),[round(v,1) for v in b])
