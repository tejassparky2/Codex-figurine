"""glue_steps.py : the real couple is printed (30 Dec 2026): 8 pictures that start from HIS photo (necks already pushed into the bodies, test spring still in the block) and end with the wobble test -> renders/Wobble-steps-1.jpg, Wobble-steps-2.jpg"""
import sys, runpy, math; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, manifold3d as mf, seat, pics, trimesh
from PIL import Image
g=runpy.run_path('projects/couple_remote_bag/heads/test_steps.py'); M,coil,arrow,card,tag,F,ball,cyl=[g[k] for k in ('M','coil','arrow','card','tag','F','ball','cyl')]
import quick_render as Q
pal=['#E6BAA8','#0E0E10','#FFFFFF','#01387B','#BB1E10','#7DB8E8','#4C4C50','#E02020','#18B050','#E8A81C']; X,Y,zt,sink=seat.SEATS['w']; w,h=1000,1050
lab=lambda P,l:(P[0],P[1],np.full(len(P[2]),l)); mv=lambda P,x=0,y=0,z=0:(P[0]+[x,y,z],P[1],P[2]); red=lambda *a,**k:lab(arrow(*a,**k),7); grn=lambda *a:lab(ball(*a),8); wire=lambda *a:lab(coil(*a),6)
def shot(P,box,yaw=0,elev=20):
    V,Fc,L,n=[],[],[],0
    for v,f,l in P: V.append(v); Fc.append(f+n); L.append(l); n+=len(v)
    return Q.Studio(np.vstack(V).astype('f4'),np.vstack(Fc),np.concatenate(L),pal,-1).shot(yaw,box,w,h-170,elev=elev,margin=.02,fast=True)
c=lambda P,box,n,t,yaw=0,elev=20: card(shot(P,box,yaw,elev),n,t,w,h)
D=seat.disc(); S=wire(0,1.05); top=S[0][:,2].max(); B=lambda z:lab(M(D,5,(0,0,z)),5); T=lambda z:lab(M(D.rotate((180,0,0)),5,(0,0,z)),5)

lay=lambda P,x,y=0,z=0:mv(P,x,y,z); hold=seat.plug().rotate((180,0,0)); body,neck,head=[pics.L('w_'+k) for k in ('body','neck','head')]; hz=hold.bounding_box()[2]
# 0 what he needs
w0,d0=c([lay(S,-17,8),lay(S,-3,8)]+[lay(B(0),x,-9,0) for x in (-20,-6,8,22)]+[lay(M(hold,0),13,9,-hz),lay(M(hold,0),29,9,-hz)],[-26,37,-16,16,-2,26],'!','You need: 2 new springs, 4 discs,\n2 holders. Do HER first',0,34)
# 1 one disc
a,da=c([S,mv(B(0),-9.5,0,.75),red((-24,0,1.3),(1,0,0),7.4,.7)],[-25,8,-6,6,-2,top+3],1,'Open the last ring a little.\nPush ONE disc in above it',0,14)
# 2 glue in the neck, neck stays in the body (drawn cut open)
n0=seat.neck_part('w'); cut=M(n0-mf.Manifold.cube((40,20,8)).translate((X-20,Y-20.2,zt-1.5)),0); rim=[(5.35*math.cos(math.radians(q)),5.35*math.sin(math.radians(q))) for q in (60,120,180)]; at=lambda P,d=0:mv(P,X,Y,zt+d)
b,db=c([body,cut,at(grn((0,0,.1),1.6,.9))]+[at(grn((x,y,.05),.65,.6)) for x,y in rim]+[red((X-3,Y-3,zt+22),(.16,.16,-1),17,.9)],[X-22,X+22,Y-14,Y+14,58,zt+23],2,'Glue DOWN IN the neck:\n1 big drop + 3 tiny',0,26)
# 3 spring in, pencil
sp=[at(S,-seat.DEEP),at(B(.02))]; pen=lab(M(cyl(6,40,1.1)+mf.Manifold.cylinder(.6,3,3).translate((0,0,41)),0),9)
e,de=c([body,cut]+sp+[at(pen),red((X+13,Y,zt+38),(0,0,-1),20,1.)],[X-22,X+22,Y-14,Y+14,58,zt+43],3,'Spring in. Press the disc 30 sec\nwith a pencil through the spring',0,14)
# 4 second disc under the top ring
Tz=top-seat.DEEP-.62; full=[body,neck]+sp
f,df=c(full+[mv(T(Tz),X-10.5,Y,zt),red((X-25,Y,zt+Tz-.5),(1,0,0),8.,.8)],[X-26,X+22,Y-14,Y+14,58,zt+30],4,'Push the 2nd disc in,\njust UNDER the top ring',0,14)
# 5 holder
hold2=M(seat.plug(0,0,top-seat.DEEP-seat.FREE),0); mid=full+[at(T(Tz))]
k,dk=c(mid+[at(grn((0,0,Tz+.2),1.6,.9))]+[at(grn((x,y,Tz+.1),.65,.6)) for x,y in ((-5,-1.2),(4.6,-2.2),(-1,-5))]+[at(hold2,11),red((X-13,Y,zt+top+22),(0,0,-1),14,.9)],[X-22,X+22,Y-14,Y+14,58,zt+top+22],5,'Glue on that disc.\nHolder on it, press 30 sec',0,16)
# 6 head
HZ=34; pz=seat.FREE+seat.PLUG; al=mid+[at(hold2)]
q6,d6=c(al+[at(grn((4.4*math.cos(math.radians(q)),4.4*math.sin(math.radians(q)),pz),.9,.7)) for q in (200,270,340)]+[mv(head,0,0,HZ),red((X-31,Y,zt+HZ+38),(0,0,-1),24,1.4)],[X-36,X+36,Y-16,Y+16,52,head[0][:,2].max()+HZ+1],6,'Glue on the holder. Head on,\nface STRAIGHT, hold 30 sec',0,4)
# 7 wobble
R=trimesh.transformations.rotation_matrix(math.radians(7),(0,1,0))[:3,:3]; pv=np.array([X,Y,zt+7.5]); hd=((head[0]-pv)@R.T+pv,head[1],head[2]); zz=head[0][:,2].max()
q7,d7=c([body,neck,hd,red((X-22,Y-22,zz-12),(-1,0,0),13,1.2),red((X+22,Y-22,zz-12),(1,0,0),13,1.2)],[X-37,X+37,Y-20,Y+20,52,zz+4],7,'Wait 5 min, then flick the head.\nSend me a video',0,4)
for dd,t,x,y in ((d0,'Leave the spring in the block: test piece',500,1005),(da,'Wire goes up through the gap in the disc',500,1005),(db,'Neck drawn cut open',500,1005),(de,"No glue on the open rings",500,1005),(df,"Gap of the disc goes to the wire",500,1005),(d6,'Then the same for him',760,1005)): tag(dd,x,y,t,36)
for nm,Q4 in (('1',(w0,a,b,e)),('2',(f,k,q6,q7))):
    o=Image.new('RGB',(2020,2*h+20),'white'); [o.paste(p,((i%2)*1020,(i//2)*(h+20))) for i,p in enumerate(Q4)]; o.save(f'projects/couple_remote_bag/renders/Wobble-steps-{nm}.jpg',quality=92); print(o.size)
