"""steps9.py w|m OUT : one head in 6 pictures with kit v8 (screw-on springs), numbered, arrows, few words.  Everything is tried DRY first, glue only at the end.  w = her (rim of the neck cut), m = him (old spring still in)"""
import sys; K=sys.argv[1]; OUT=sys.argv[2]; sys.path[:0]=['scripts','projects/couple_remote_bag/twist']; src=open('projects/couple_remote_bag/twist/look8.py',encoding='utf-8').read().split("if __name__")[0].replace("OUT=sys.argv[1]; SP=sys.argv[2] if len(sys.argv)>2 else '#8F9399'","SP='#8F9399'"); exec(src); import math
PAL=PAL+['#F07A1E','#4FA3E0']; x,y,zt,_=seat.SEATS[K]; pl=zt+1; a,s,h,t=parts(K); HER=K=='w'; who='her' if HER else 'his'; fine=lambda m,c:msh(m.refine_to_length(.4),c); nk=man(K+'_neck'); nk=r.cutneck(nk,x,y,zt) if HER else nk; disc=seat.disc().translate((x,y,zt)); RED='#E02020'; f=lambda n:ImageFont.truetype('arialbd.ttf',n)
def st(G): V=np.vstack([q[0] for q in G]); c=np.cumsum([0]+[len(q[0]) for q in G]); return Q.Studio(V.astype('f4'),np.vstack([q[1]+c[i] for i,q in enumerate(G)]),np.concatenate([q[2] for q in G]),PAL,-1)
up=lambda q,dz:(q[0]+[0,0,dz],q[1],q[2]); sp=lambda dz:(s[0]+[0,0,dz],s[1],np.full(len(s[1]),5)); mv=lambda m,dz:m.translate((0,0,dz)); bd=[L('w_body_u2' if HER else 'm_body'),fine(nk,0),fine(disc,0)]
stub=lambda z,hh:p8.cyl(.75,hh).translate((x+4.42*math.cos(.3),y+4.42*math.sin(.3),z)); W,H=760,760; I=Image.new('RGB',(3*W,2*(H+190)),'white'); D_=ImageDraw.Draw(I)
lay=lambda P:(np.c_[P[0][:,2]-P[0][:,2].min(),P[0][:,1]-P[0][:,1].mean(),-(P[0][:,0]-P[0][:,0].mean())],P[1],P[2]); g=p8.gauge().translate((-11.75,-8.5,0)); sl=lay(sp(0)); sl=(sl[0]+[-7.7,0,3.8],sl[1],sl[2])
ox,oy=np.array(p8.OFF[K])+p8.SH[K]; zz=p8.HN[K]; tp=zz+1.84+LO+p8.BHK[K]; rg=lambda D,d,z,hh:p8.cyl(D,hh,z)-p8.cyl(d,hh+2,z-1); LI=3.5 if HER else 7.5; GEL=[p8.cyl(12.6 if HER else 10.6,.7,-.75),rg(8.6,7.0,zz+.2,1.6).translate((ox,oy,0)),rg(8.6,7.0,tp-p8.BHK[K]-1.8,1.6).translate((ox,oy,0)),p8.cyl(7.,.5,tp).translate((*p8.SH[K],0))]
hd=L(K+'_head_u1'); plug=seat.plug(x,y,zt); dh=seat.disc().rotate((180,0,0)).translate((x,y,zt+seat.FREE)); box=lambda w,lo,hi:[x-w,x+w,y-w,y+w,pl+lo,pl+hi]
if HER:
    torn=(man('w_neck')^p8.M.cube((30,30,2.2)).translate((x-15,y-15,pl-.01)))^p8.sector(-35,75,h=200,z=0).translate((x,y,0)); p1=(st(bd+[msh(torn.refine_to_length(.5),6)]),35,40,box(15,-14,8),'Cut the rest of the old rim (orange).','A little LOWER than the round plate.',((.88,.10),(.56,.24)))
else:
    P_,F_=spring(.66,8.2,3.0,14.,60,10); old=(P_*[1,1,1.9]+[x,y,pl-1],F_,np.full(len(F_),6)); p1=(st(bd+[old,up(L('m_head_u1'),13)]),0,2,[x-25,x+25,y-22,y+22,pl-14,pl+49],'Pull his head up, cut the old spring','(orange). Do NOT cut the neck.',((.92,.82),(.56,.69)))
low=lambda m,c:fine(m.rotate((180,0,0)),c); p2=(st([low(seat.plug(),0),low(seat.disc().rotate((180,0,0)).translate((0,0,0)),0),msh(p8.cyl(.75,3.6).translate((4.42*math.cos(-.2),4.42*math.sin(-.2),.2)).refine_to_length(.3),6)]),-20,38,[-10,10,-10,10,-5,8],f'Old wire (orange) on the plate in {who} head'+(':' if HER else ''),('longer than 1 mm? ' if HER else 'and neck: over 1 mm? ')+'Bend it till it snaps.',((.95,.12),(.80,.33)))
sc=[p1,p2,(st([fine(g,0),sl]),0,62,[-15,15,-11,11,-4,9],'New spring must just fill the window.','Too short: pull it. Too long: press it.',None),
 (st([fine(a,0),sp(4.5),fine(mv(h,9),0)]),0,16,box(14,-1,33),'Screw a pin on each end, two turns.','No glue. Both notches on the same side.',((.86,.52),(.64,.71))),
 (st(bd+[fine(mv(a,5 if HER else 8),0),sp(5 if HER else 8),fine(mv(h,5 if HER else 8),0)]),0,18,[x-20,x+20,y-16,y+16,pl-17,pl+30],'Stand it in the neck, notch to the front.',f'Put {who} head on, tap it. Still no glue.',((.86,.42),(.60,.62))),
 (st(bd+[fine(mv(a,LI),0),sp(LI),fine(mv(h,LI),0)]+[msh(q.translate((x,y,pl+LI)).refine_to_length(.5),7) for q in GEL]),0,16,box(15,-5,31),'Swings well? Gel only at the 4 blue places,','none on the open rings. Tape it for 1 day.',None)]
def arr(p,q,w=14,c=RED): D_.line((*p,*q),fill=c,width=w); an=math.atan2(q[1]-p[1],q[0]-p[0]); D_.polygon([q]+[(q[0]-46*math.cos(an+k),q[1]-46*math.sin(an+k)) for k in(.45,-.45)],fill=c)
for i,(S,yw,el,bx,l1,l2,ar) in enumerate(sc):
    X,Y=(i%3)*W,(i//3)*(H+190); I.paste(S.shot(yw,bx,W-16,H,elev=el,margin=.02),(X+8,Y+180)); D_.ellipse((X+14,Y+16,X+94,Y+96),fill=RED); D_.text((X+54,Y+56),str(i+1),font=f(56),fill='white',anchor='mm')
    for j,l in enumerate((l1,l2)):
        n=31
        while D_.textlength(l,font=f(n))>W-122: n-=1
        D_.text((X+108,Y+18+44*j),l,font=f(n),fill='black')
    if ar: u,v=ar; arr((X+u[0]*W,Y+180+u[1]*H),(X+v[0]*W,Y+180+v[1]*H))
    D_.rectangle((X+3,Y+3,X+W-3,Y+H+187),outline='#BBBBBB',width=3)
D_.text((3*W-20,2*(H+190)-14),'HER head' if HER else 'HIS head',font=f(44),fill='#666666',anchor='rs'); I.save(OUT,quality=90)
