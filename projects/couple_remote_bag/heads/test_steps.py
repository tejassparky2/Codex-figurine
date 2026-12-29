"""test_steps.py : picture instructions for the holder test (real part shapes, red 3D arrows, few big words) -> renders/Test-1-fit.jpg, Test-2-lock.jpg, Test-3-pull.jpg"""
import sys, math, json; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, quick_render as Q, seat, manifold3d as mf
from PIL import Image, ImageDraw, ImageFont
Q.whiten(); pal=['#E6BAA8','#4C4C50','#7DB8E8','#E02020','#18B050','#CFEAF8','#1F6FD0','#C9CDD3']; SK,WIRE,DISC,RED,GLUE,WATER,CAP,GREY=range(8); R='projects/couple_remote_bag/renders/'; cyl=seat.cyl; mf.set_circular_segments(96)
def M(m,l,t=(0,0,0)): u=m.translate(t).to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); v=np.asarray(u.vert_properties)[:,:3].astype(float); return v[f].reshape(-1,3),np.arange(3*len(f)).reshape(-1,3),np.full(len(f),l)      # every face its own corners: crisp edges
def tube(c,r,l,m=12): T=np.gradient(c,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; u=np.cross(T,[.03,.02,1.]); u/=np.linalg.norm(u,axis=1)[:,None]; w=np.cross(T,u); b=np.arange(m)*2*math.pi/m; v=(c[:,None]+r*(np.cos(b)[None,:,None]*u[:,None]+np.sin(b)[None,:,None]*w[:,None])).reshape(-1,3); i=np.arange((len(c)-1)*m); j=i//m*m+(i+1)%m; return v,np.r_[np.c_[i,j,i+m],np.c_[j,j+m,i+m]],np.full(2*len(i),l)
def coil(dz=0,pry=0.,stretch=1.): a=np.linspace(0,2*math.pi*5.6,900); n=a/2/math.pi; m=np.minimum(n,4.7); z=.28+np.where(m<1,0,np.where(m<2,np.maximum(m-1,0)**1.3*2.6,2.6+(m-2)*4.8))*stretch+pry*np.clip((n-.98)/.16,0,1)+np.maximum(n-4.7,0)*.5; r=4.475; return tube(np.c_[r*np.cos(a-.2),r*np.sin(a-.2),z+dz],.275,WIRE)
def arrow(p,d,L,r=.8): d=np.array(d,float)/np.linalg.norm(d); a=cyl(2*r,L-3*r,0)+cyl(5*r,3.4*r,L-3.4*r,.05); th=math.degrees(math.acos(d[2])); ph=math.degrees(math.atan2(d[1],d[0])); return M(a.rotate((0,th,0)).rotate((0,0,ph)),RED,tuple(p))
def ball(p,r,h): return M(mf.Manifold.sphere(1,32).scale((r,r,h)),GLUE,p)
def flip(P): return [(np.c_[v[:,0],-v[:,1],-v[:,2]],f,l) for v,f,l in P]
def shot(P,box,W,H,yaw=0,elev=24):
    V,F,L,n=[],[],[],0
    for v,f,l in P: V.append(v); F.append(f+n); L.append(l); n+=len(v)
    return Q.Studio(np.vstack(V).astype('f4'),np.vstack(F),np.concatenate(L),pal,-1).shot(yaw,box,W,H,elev=elev,margin=.02,fast=True)
F=lambda s:ImageFont.truetype('arialbd.ttf',s)
def card(im,n,t,W,H,top=170):                                                       # white card: big green number + a few words
    o=Image.new('RGB',(W,H),'white'); o.paste(im,(0,top)); d=ImageDraw.Draw(o); d.ellipse((24,24,134,134),fill='#0A7A3D'); d.text((79,79),str(n),font=F(74),fill='white',anchor='mm'); d.multiline_text((160,79),t,font=F(50),fill='black',anchor='lm',spacing=8); d.rectangle((0,0,W-1,H-1),outline='#D0D4D8',width=3); return o,d
def tag(d,x,y,t,s=40,c='black',b='#0A7A3D'): q=d.multiline_textbbox((x,y),t,font=F(s),anchor='mm',spacing=6,align='center'); d.rounded_rectangle((q[0]-14,q[1]-10,q[2]+14,q[3]+12),12,fill='white',outline=b,width=4); d.multiline_text((x,y),t,font=F(s),fill=c,anchor='mm',spacing=6,align='center')
# --- the block and the three parts, seen from the side with the dots
z=np.load('projects/couple_remote_bag/heads/a1/w/p_block.npz'); v=z['v']-[(z['v'][:,0].min()+z['v'][:,0].max())/2,(z['v'][:,1].min()+z['v'][:,1].max())/2,0]; g0=z['f'].astype(np.int64); blk=(np.c_[v[:,1],-v[:,0],v[:,2]][g0].reshape(-1,3),np.arange(3*len(g0)).reshape(-1,3),np.full(len(g0),GREY)); H0=11.
dots=[M(cyl(1.25,.75,H0-.7),WIRE,(y-1.2*i+2.4*j,-8.1,0)) for i,y in enumerate((-19,0,19)) for j in range(i+1)]
turn=lambda m:m.rotate((0,0,-90))
def nk(k): X,Y,zt,s=seat.SEATS[k]; return turn(seat.neck_part(k).translate((-X,-Y,H0-1.2-seat.FOOT[k][0])))
hold=seat.plug().rotate((180,0,0)); dk=seat.disc()
def three(u): return dots+[blk,M(nk('w'),SK,(-19,0,u)),M(nk('m'),SK,(0,0,u)),M(turn(hold),SK,(19,0,H0-.6+u))]
W,H=1500,1080; bx=[-30,30,-9,9,0,54]
a,d1=card(shot(three(27)+[arrow((x,0,27 if x<1 else 30),(0,0,-1),11.5 if x<1 else 14.5,.75) for x in (-19,0,19)],[-30,30,-9,9,0,60],W,H-170,elev=30),1,'Push the 3 parts into the block.  NO glue!',W,H)
b,d2=card(shot(three(0),bx,W,H-170,elev=30),2,'They must slide in by hand and stand straight.\nThen take them out again.',W,H)
A=(a,d1,b,d2)
# --- lock the spring on the spare holder
top=0.; w,h=1000,1000; bl=[-15,11,-9,9,-3.6,27]
c3,d3=card(shot([coil(3,.95),M(dk,DISC,(-9.5,0,3.6)),arrow((-25,0,4.1),(1,0,0),8.3,.7)],[-25,5,-5,5,1.5,30],w,h-170,yaw=-30),3,'Slide a disc into the spring,\njust above the last ring',w,h)
rim=[(5.35*math.cos(math.radians(q)),5.35*math.sin(math.radians(q))) for q in (110,180,250)]
c4,d4=card(shot([M(hold,SK),ball((0,0,.1),1.7,.7)]+[ball((x,y,.05),.62,.5) for x,y in rim],[-8.5,8.5,-8.5,8.5,-3.6,3],w,h-170,yaw=-40,elev=48),4,'Super glue on the SPARE\nholder: 1 big + 3 tiny drops',w,h)
c5,d5=card(shot([M(hold,SK),coil(-seat.DEEP,1.05),M(dk,DISC,(0,0,.02)),arrow((-6.6,-3.5,11),(.18,.1,-1),9.5,.6)],bl,w,h-170,yaw=-40),5,'Spring on the holder. Press\nthe disc down 30 seconds',w,h)
c6,d6=card(shot([M(hold,SK),coil(-seat.DEEP,1.05),M(dk,DISC,(0,0,.02))],[-9,9,-9,9,-3.6,9],w,h-170,yaw=-40,elev=18),6,'Last ring is now UNDER\nthe disc. Wait 1 hour',w,h)
# --- pull test
bot=mf.Manifold.batch_hull([cyl(15,.2,0),cyl(16,.2,1),cyl(16,.2,30),cyl(6,.2,37)])+cyl(6,3,36.9); cap=cyl(7,3,39.4)
up=flip([M(hold,SK),coil(-seat.DEEP,1.05,1.25),M(dk,DISC,(0,0,.02))]); zb=min(v[:,2].min() for v,_,_ in up); s1=np.c_[np.zeros(60)+np.linspace(4.45,0,60),np.zeros(60),np.linspace(zb+.6,zb-13,60)]; s2=s1*[-1,1,1]; knot=zb-13
P=up+[tube(s1,.22,GREY),tube(s2,.22,GREY),M(bot,WATER,(0,0,knot-42.4)),M(cap,CAP,(0,0,knot-42.4))]+[M(cyl(1.2,1.,-.5),GREY,(x,0,zb+.4)) for x in (-4.45,4.45)]
c7,d7=card(shot(P,[-17,17,-9,9,knot-43,5],W,1330,yaw=0,elev=6),7,'Hang a full 500 ml bottle on the spring for 10 seconds',W,1500)
good=[M(hold,SK),coil(-seat.DEEP,1.05),M(dk,DISC,(0,0,.02))]; bad=[M(hold,SK),coil(1.9,1.05),M(dk.rotate((0,-14,0)),DISC,(0,0,2.9))]; bb=[-9,9,-9,9,-3.6,11]
g=shot(good,bb,750,700,yaw=-40,elev=16); e=shot(bad,bb,750,700,yaw=-40,elev=16)
# --- words on the pictures
tag(d7,1130,235,'Hold here'); d7.line((985,235,865,235),fill='#0A7A3D',width=6); tag(d7,1090,690,'String through\nthe last ring'); d7.line((935,690,800,700),fill='#0A7A3D',width=6)
tag(d1,300,1010,'1 dot = HER neck'); tag(d1,750,1010,'2 dots = HIS neck'); tag(d1,1200,1010,'3 dots = head holder')
o=Image.new('RGB',(W,2*H+20),'white'); o.paste(a,(0,0)); o.paste(b,(0,H+20)); o.save(R+'Test-1-fit.jpg',quality=93)
o=Image.new('RGB',(2*w+20,2*h+20),'white'); [o.paste(c,((i%2)*(w+20),(i//2)*(h+20))) for i,c in enumerate((c3,c4,c5,c6))]; o.save(R+'Test-2-lock.jpg',quality=93)
o=Image.new('RGB',(W,1500+20+900),'white'); o.paste(c7,(0,0)); o.paste(g,(0,1720)); o.paste(e,(750,1720)); d=ImageDraw.Draw(o); d.text((375,1590),'GOOD',font=F(80),fill='#0A7A3D',anchor='mm'); d.text((1125,1590),'BAD',font=F(80),fill='#D81E1E',anchor='mm'); d.text((375,1668),'disc still flat',font=F(44),fill='black',anchor='mm'); d.text((1125,1668),'disc or ring came off',font=F(44),fill='black',anchor='mm'); d.line((750,1560,750,2400),fill='#D0D4D8',width=4); o.save(R+'Test-3-pull.jpg',quality=93)
