"""neck_ring.py sim | plate : 30 Dec ~19:00 owner "Mistakenly cutted this": the rim of HER neck (13.4 / 11.6 mm, it hides the spring) is cut off, its rest is torn; the small round plate inside is still there.
RING = new rim: he trims the rest level with the plate, glues the pin (pins.py) on the plate, pushes the spring on, then the ring slides down over the spring and rests on the foot of the pin (flat step), 0.22 mm above the plate so a rough cut below does not lift it.
Outside 13.4 -> 12.6 mm at the top = a little more room to swing than the old rim.  Printed upside down: no overhang, smooth top edge."""
import sys,math; A=sys.argv[1:]; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; import numpy as np,manifold3d as mf,twist as t,pins as p,seat; M,cyl,vol=t.M,t.cyl,t.vol
LIFT,TOP,OD0,OD1,FOOT,IN=.22,4.6+p.UP,13.4,12.6,11.3+.3,10.6; LEDGE=9.2          # heights over the plate (= old lock disc); her head stands p.UP + 0.6 higher (her_pin.py), so the rim too
def ring(): return cyl(OD0,TOP-LIFT,LIFT,OD1)-cyl(FOOT,p.BASE+.02,0)-cyl(LEDGE,20,0)-cyl(LEDGE,.7,p.BASE+.9,IN)-cyl(IN,20,p.BASE+1.59)
def cutneck(nk,x,y,zt): return nk-cyl(30,30,zt+1).translate((x,y,0))
if __name__=='__main__' and 'sim' in A:
    from touch_where_lib import *
    x,y,zt,sk=seat.SEATS['w']; pl=zt+1; nk=cutneck(N['w'],x,y,zt); pn=p.pin(6.7).translate((x,y,pl)); r=ring().translate((x,y,pl)); sp=cyl(7.8,p.MOVE+2*p.GRIP).translate((x,y,pl+p.BASE)); print('ring',[round(v,2) for v in ring().bounding_box()],'pieces',len(ring().decompose()))
    print('ring on its way down over spring and pin: overlap',max(round(vol(r.translate((0,0,d)),pn+sp),3) for d in np.arange(0.01,20,.7)),'| on the cut neck',round(vol(r,nk),3),'| rests on the foot mm2',round((ring().slice(p.BASE+.1)^p.pin(6.7).slice(p.BASE-.05)).area(),1),'| air beside the spring',round((IN-7.8)/2,1))
    c=[(x,y,pl+p.BASE+p.GRIP+p.MOVE/2)]; pv=np.array(c[0]); new=(B['w']+nk+r+pn).simplify(.03); old=(B['w']+N['w']).simplify(.03)
    for hn,h in (('old head',HD['w']),('head with more room',man('room_w'))):
        for nm,b in (('old rim',old),('new ring',new)):
            o={}
            for n,ax in DIR.items(): o[n]=next((a for a in range(4,25,2) if (h.transform((lambda R:np.c_[R,pv-R@pv+np.array([0,0,p.UP+.6 if nm!='old rim' else 0])])(rot(a,ax)))^b).volume()>.05),24)
            print(hn,nm,'leans before it touches (deg):',o)
if __name__=='__main__' and 'plate' in A: t.save('neck_ring',ring()); x,y,zt,_=seat.SEATS['w']; t.save('g_ring',ring().translate((x,y,zt+1.03))); z=np.load('projects/couple_remote_bag/heads/w/w_neck.npz'); t.save('g_neck_cut',cutneck(M(mf.Mesh(z['v'].astype('f4'),z['f'].astype('u4'))),x,y,zt)); import her_pin as h; q,e=h.her(6.7,2,7.); t.save('g_hpin',(q^t.cyl(30,.5)).rotate((180,0,0)).translate((x+h.E*h.U[0],y+h.E*h.U[1],zt+seat.FREE-1-.02))); t.save('g_wdisc',seat.disc().rotate((180,0,0)).translate((x,y,zt+seat.FREE))); t.save('g_pin_w',p.pin(6.7).translate((x,y,zt+1.02))); t.save('neck_rings_p',M.compose([ring().rotate((180,0,0)).translate(q+(TOP,)) for q in((28.,-23.4),(28.,-7.6))])); print('saved')
