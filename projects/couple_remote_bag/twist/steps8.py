"""steps8.py OUT : HER head in 6 pictures with kit v8 (screw-on springs), numbered, arrows, few words (rule visual-instructions).  Everything is tried DRY first, glue only at the end."""
import sys; OUT=sys.argv[1]; sys.path[:0]=['scripts','projects/couple_remote_bag/twist']; src=open('projects/couple_remote_bag/twist/look8.py',encoding='utf-8').read().split("if __name__")[0].replace("OUT=sys.argv[1]; SP=sys.argv[2] if len(sys.argv)>2 else '#8F9399'","SP='#8F9399'").replace('#BB1D11,','#BB1D11,'); exec(src); import math
PAL=PAL+['#F07A1E','#4FA3E0']; x,y,zt,_=seat.SEATS['w']; pl=zt+1; a,s,h,t=parts('w'); fine=lambda m,c:msh(m.refine_to_length(.4),c); stump=r.cutneck(man('w_neck'),x,y,zt); torn=(man('w_neck')^p8.M.cube((30,30,2.2)).translate((x-15,y-15,pl-.01)))^p8.sector(-35,75,h=200,z=0).translate((x,y,0)); disc=seat.disc().translate((x,y,zt))
def st(G): V=np.vstack([q[0] for q in G]); c=np.cumsum([0]+[len(q[0]) for q in G]); return Q.Studio(V.astype('f4'),np.vstack([q[1]+c[i] for i,q in enumerate(G)]),np.concatenate([q[2] for q in G]),PAL,-1)
sp=lambda dx,dy,dz:(s[0]+[dx,dy,dz],s[1],np.full(len(s[1]),5)); bd=[L('w_body_u2'),fine(stump,0),fine(disc,0)]; f=lambda n:ImageFont.truetype('arialbd.ttf',n); RED='#E02020'
mv=lambda m,dz:m.translate((0,0,dz)); W,H=760,760; I=Image.new('RGB',(3*W,2*(H+190)),'white'); D_=ImageDraw.Draw(I); o0=np.array([x,y,pl])
lay=lambda P:(np.c_[P[0][:,2]-P[0][:,2].min(),P[0][:,1]-P[0][:,1].mean(),-(P[0][:,0]-P[0][:,0].mean())],P[1],P[2])
g=p8.gauge(); g=g.translate((-12,-8.5,0)); sl=lay(sp(0,0,0)); sl=(sl[0]+[-7.9,0,3.8],sl[1],sl[2])
ox,oy=np.array(p8.OFF['w'])+p8.SH['w']; zz=p8.HN['w']; tp_=zz+1.84+LO+p8.BH; rg=lambda D,d,z,hh:p8.cyl(D,hh,z)-p8.cyl(d,hh+2,z-1); GEL=[rg(13.8,13.0,-.35,.7),rg(8.6,7.0,zz+.2,1.6).translate((ox,oy,0)),rg(8.6,7.0,tp_-p8.BH-1.8,1.6).translate((ox,oy,0)),p8.cyl(7.,.5,tp_).translate((*p8.SH['w'],0))]
sc=[(st(bd+[msh(torn.refine_to_length(.5),6)]),35,40,[x-15,x+15,y-15,y+15,pl-14,pl+8],'1','Cut the rest of the old rim (orange).','A little LOWER than the round plate.'),
 (st([fine(g,0),sl]),0,62,[-15,15,-11,11,-4,9],'2','Spring must just fill the window (16 mm).','Too short: pull it. Too long: press it.'),
 (st([fine(a,0),sp(0,0,7)]),0,24,[x-13,x+13,y-13,y+13,pl-2,pl+25],'3','Screw the spring on her new neck.','Two turns, under the lip. No glue.'),
 (st([fine(a,0),sp(0,0,0),fine(mv(h,7),0)]),0,14,[x-14,x+14,y-14,y+14,pl-2,pl+29],'4','Screw the head pin on top, two turns.','Turn it: notch over the line on the neck.'),
 (st(bd+[fine(mv(a,5),0),sp(0,0,5),fine(mv(h,5),0)]),0,18,[x-20,x+20,y-16,y+16,pl-19,pl+28],'5','Stand it on the plate, notch to the front.','Put her head on and tap it. Still no glue.'),
 (st(bd+[fine(a,0),sp(0,0,0),fine(h,0)]+[msh(q.translate((x,y,pl)).refine_to_length(.5),7) for q in GEL]),0,16,[x-13,x+13,y-13,y+13,pl-4,pl+23],'6','Swings well? Gel only at the 4 blue places,','none on the open rings. Tape it for 1 day.')]
AR={2:((.80,.30),(.62,.52)),3:((.84,.10),(.62,.22)),4:((.86,.36),(.60,.60)),0:((.88,.10),(.56,.24)),1:None,5:None}
def arr(p,q,w=14,c=RED): D_.line((*p,*q),fill=c,width=w); an=math.atan2(q[1]-p[1],q[0]-p[0]); D_.polygon([q]+[(q[0]-46*math.cos(an+k),q[1]-46*math.sin(an+k)) for k in(.45,-.45)],fill=c)
for i,(S,yw,el,bx,n,l1,l2) in enumerate(sc):
    X,Y=(i%3)*W,(i//3)*(H+190); I.paste(S.shot(yw,bx,W-16,H,elev=el,margin=.02),(X+8,Y+180)); D_.ellipse((X+14,Y+16,X+94,Y+96),fill=RED); D_.text((X+54,Y+56),n,font=f(56),fill='white',anchor='mm'); D_.text((X+108,Y+18),l1,font=f(31),fill='black'); D_.text((X+108,Y+62),l2,font=f(31),fill='black')
    if AR[i]: u,v=AR[i]; arr((X+u[0]*W,Y+180+u[1]*H),(X+v[0]*W,Y+180+v[1]*H))
    D_.rectangle((X+3,Y+3,X+W-3,Y+H+187),outline='#BBBBBB',width=3)
I.save(OUT,quality=90)
