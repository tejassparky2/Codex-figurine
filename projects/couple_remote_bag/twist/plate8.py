"""plate8.py : kit v8 on one small A1 plate: per head NECK PIN + HEAD PIN (two of each = one spare), 2 spare round plates (if the old one came out of a head), the window that measures the spring.  Also saves the parts in place (g8_*.npz) for glue_area.py, and tests every way in."""
import sys; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; import json,numpy as np,pins8 as p8,seat; M=p8.M
from touch_where_lib import N,HD,man; import neck_ring as r
P=[]; J=[]
def put(n,m,x,y): P.append(m.translate((x,y,0))); J.append([n,x,y])
for i,y in enumerate((-9.,8.)): put('HER neck',p8.neck_pin('w'),-27,y); put('HER head',p8.head_pin('w'),-10,y); put('HIS head',p8.head_pin('m'),8,y); put('HIS neck',p8.neck_pin('m'),24,y)
for i,x in enumerate((24.,10.)): put('round plate',seat.disc(),x,-24.5)
put('spring window',p8.gauge().translate((-12,-8.5,0)),-14.5,-26.5)
a=M.compose(P); print('pieces',len(a.decompose()),'box',[round(v,1) for v in a.bounding_box()],'cm3',round(a.volume()/1000,2),'smallest gap',round(min(P[i].min_gap(P[j],3.) for i in range(len(P)) for j in range(i)),2)); p8.save('plate8',a); json.dump(J,open('projects/couple_remote_bag/twist/w/plate8_map.json','w'))
stub=lambda x,y,z,s,q:p8.cyl(.7,.9).translate((4.42*np.cos(q),4.42*np.sin(q),0 if s>0 else -.9)).translate((x,y,z))                                   # rest of the old wire, 0.9 mm high, any angle
for k,nm in(('w','HER'),('m','HIM')):
    x,y,zt,sk=seat.SEATS[k]; pl=zt+1; sx,sy=p8.SH[k]; nk=man('w_neck') if k=='w' else man('m_neck'); nk=r.cutneck(nk,x,y,zt) if k=='w' else nk; hd=man(k+'_head_u1')+seat.plug(x,y,zt); dn=seat.disc().translate((x,y,zt)); top=zt+seat.FREE-1; dh=seat.disc().rotate((180,0,0)).translate((x,y,zt+seat.FREE)); a=p8.neck_pin(k).translate((x,y,pl+.02)); h=p8.head_pin(k).rotate((180,0,0)).translate((x,y,top-.02)); v=lambda q:round(max(q),3)
    print(nm,'neck pin on its way in: overlap',v([p8.vol(a.translate((0,0,d)),nk+dn) for d in(0,.5,1,2,4,8)]),'| head pin on its way in',v([p8.vol(h.translate((0,0,-d)),hd+dh) for d in(0,.3,.6,1,2,4,8,12,16)]),'| pushed 0.6 mm to a side',v([p8.vol(h.translate((.6*c,.6*s,-d)),hd) for c,s in((1,0),(-1,0),(0,1),(0,-1)) for d in(0,.5,2,6)]),'| old wire 0.9 high, any turn: neck',v([p8.vol(stub(x,y,pl,1,q),a) for q in np.arange(0,6.3,.3)]),'head',v([p8.vol(stub(x,y,top,-1,q),h) for q in np.arange(0,6.3,.3)]))
    p8.save(f'g8_{k}_npin',p8.neck_pin(k).translate((x,y,pl+.02))); p8.save(f'g8_{k}_hpin',h); p8.save(f'g8_{k}_ndisc',dn); p8.save(f'g8_{k}_hdisc',dh); p8.save(f'g8_{k}_neck',nk)
