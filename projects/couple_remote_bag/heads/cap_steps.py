"""cap_steps.py : from HIS photo (spring + flat holder stand in her neck, head loose): why it did not hold, and 4 steps with the cone cap -> renders/Head-fix-steps.jpg"""
import sys, runpy, math; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, manifold3d as mf, seat, pics
from PIL import Image, ImageDraw
g=runpy.run_path('projects/couple_remote_bag/heads/test_steps.py'); M,coil,arrow,card,tag,F,ball,cyl=[g[k] for k in ('M','coil','arrow','card','tag','F','ball','cyl')]
import quick_render as Q
pal=['#E6BAA8','#0E0E10','#FFFFFF','#01387B','#BB1E10','#7DB8E8','#4C4C50','#E02020','#18B050','#E8A81C','#8E9096']; X,Y,zt,sink=seat.SEATS['w']; w,h=1000,1050; c0=zt+seat.FREE; H=2.2
lab=lambda P,l:(P[0],P[1],np.full(len(P[2]),l)); mv=lambda P,x=0,y=0,z=0:(P[0]+[x,y,z],P[1],P[2]); red=lambda *a,**k:lab(arrow(*a,**k),7); grn=lambda *a:lab(ball(*a),8)
flip=lambda P:(np.c_[P[0][:,0],-P[0][:,1],-P[0][:,2]],P[1],P[2])
def shot(P,box,yaw=0,elev=20):
    V,Fc,L,n=[],[],[],0
    for v,f,l in P: V.append(v); Fc.append(f+n); L.append(l); n+=len(v)
    return Q.Studio(np.vstack(V).astype('f4'),np.vstack(Fc),np.concatenate(L),pal,-1).shot(yaw,box,w,h-170,elev=elev,margin=.02,fast=True)
c=lambda P,box,n,t,yaw=0,elev=20: card(shot(P,box,yaw,elev),n,t,w,h)
cap=mf.Manifold.cylinder(.25,6.0,6.25,96)+mf.Manifold.cylinder(5.15,6.25,1.1,96).translate((0,0,.24)); hold=(cyl(seat.PD-.5,.25,0,seat.PD)+cyl(seat.PD,H-.25,.24)).rotate((180,0,0)).translate((0,0,H)); body,neck,head=[pics.L('w_'+k) for k in ('body','neck','head')]
S=lab(coil(-seat.DEEP,1.05),6); disc=lambda z,f=False:lab(M(seat.disc().rotate((180,0,0)) if f else seat.disc(),5,(0,0,z)),5); at=lambda P,d=0.:mv(P,X,Y,d); tz=seat.FREE; st=[at(S,zt),at(disc(.02),zt),at(disc(tz-.02,True),zt),at(M(hold,0),c0)]
z=np.load('projects/couple_remote_bag/heads/w/w_head_u1.npz'); hm=mf.Manifold(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32))); k=hm-mf.Manifold.cube((90,60,120)).translate((X-45,Y-60,c0-60)); half=M(k^mf.Manifold.cube((44,60,46)).translate((X-22,Y-1,c0-19)),10); half2=M(k^mf.Manifold.cube((44,61,46)).translate((X-22,Y-60,c0-19)),10)
# why
bx=[X-19,X+19,Y-10,Y+10,c0-15,c0+15]
a,da=c([half]+[at(M(hold,0),c0-.1),at(disc(tz-.02,True),zt),at(S,zt)]+[at(grn((x,0,0),.8,.6),c0+H) for x in (-3.5,0,3.5)],bx,'!','WHY: the hole is a cone.\nGlue on top touches nothing',0,3)
b,db=c([body,neck]+st+[at(M(cap,9),c0+H+9),at(grn((0,0,0),2.2,.7),c0+H),red((X-13,Y,c0+27),(0,0,-1),14,.9)],[X-22,X+22,Y-14,Y+14,60,c0+28],1,'Scrape old glue off. Glue the\ncap on, FLAT side down, 30 sec',0,16)
rim=[(4.6*math.cos(math.radians(q)),4.6*math.sin(math.radians(q))) for q in range(0,360,60)]
hc=[at(grn((r[0]*.93,r[1]*.93,0),.75,.75),c0+H+1.6) for r in rim]
e,de=c([body,neck]+st+[at(M(cap,9),c0+H)]+hc,[X-22,X+22,Y-14,Y+14,60,c0+18],2,'Glue all round the CONE\nand on the side of the holder',0,22)
zz=-c0; low=lambda d:[flip(q) for q in [half2,at(M(hold,0),c0-.1-d),at(M(cap,9),c0-.1-d+H),at(disc(tz-.02,True),zt-d)]]
nk=lambda d:flip(mv(M(seat.neck_part('w'),0),0,0,-d)); sq=lambda f0:lab(M(mf.Manifold(),0) if 0 else coil(-seat.DEEP,1.05),6)
f,df=c(low(15)+[flip(at(S,zt-15)),nk(15),red((X-15,-Y,zz+40),(0,0,-1),17,.9)],[X-22,X+22,-Y-12,-Y+12,zz-14,zz+42],3,'Head UPSIDE DOWN.\nCone in, down to the end',0,8)
S2=coil(-seat.DEEP,1.05); S2=(S2[0]*[1,1,.62],S2[1],np.full(len(S2[2]),6)); P4=low(0)+[flip((S2[0]+[X,Y,c0-S2[0][:,2].max()+.5],S2[1],S2[2])),flip(mv(M(seat.neck_part('w'),0),0,0,7.7))]
q4,d4=c(P4+[red((X-15,-Y,zz+31),(0,0,-1),17,.9)],[X-22,X+22,-Y-12,-Y+12,zz-14,zz+42],4,'Turn the face straight. PUSH the\nbody down, spring tight, 1 min',0,8)
tag(da,500,1005,'Head drawn cut open',36); tag(df,500,1005,'Head drawn cut open',36); tag(d4,500,1005,'Body not drawn, only the neck',36); tag(db,500,1005,'Cone points up, into the head',36)
o=Image.new('RGB',(2020,3*h+40),'white'); o.paste(a,(0,0)); [o.paste(p,((i%2)*1020,(i//2)*(h+20))) for i,p in enumerate((a,b,e,f,q4))]
d=ImageDraw.Draw(o); d.multiline_text((1040,2*(h+20)+120),'5   Let go, wait 10 minutes,\n     then turn her up\n     and flick the head.\n\n     The same for him:\n     2 caps are spare.',font=F(56),fill='black',spacing=18); o.save('projects/couple_remote_bag/renders/Head-fix-steps.jpg',quality=92); print(o.size)
