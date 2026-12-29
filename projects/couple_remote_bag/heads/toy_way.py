"""toy_way.py : spring twisted on a printed thread (as in toys) beside our lock disc: how many rings stay free -> renders/Toy-way-or-disc.jpg"""
import sys, runpy, math; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, manifold3d as mf, seat
from PIL import Image, ImageDraw
g=runpy.run_path('projects/couple_remote_bag/heads/test_steps.py'); M,tube,shot,tag,F=[g[k] for k in ('M','tube','shot','tag','F')]; SK,WIRE,DISC,RED=0,1,2,3; r=4.475; T=5.6
def z(n): m=np.clip(n,0,4.7); return .28+np.where(m<1,0,np.where(m<2,np.maximum(m-1,0)**1.3*2.6,2.6+(m-2)*4.8))+np.maximum(n-4.7,0)*.5
def ring(a,b,l,dz,w=.31): n=np.linspace(a,b,int(160*(b-a))+8); q=2*math.pi*n-.2; return tube(np.c_[r*np.cos(q),r*np.sin(q),z(n)+dz],w,l)
top=float(z(np.array([T]))[0]); hold=seat.plug().rotate((180,0,0)); cyl=seat.cyl
def thread(h,flip=False):                                                              # post with a groove that follows the wire
    p=cyl(13,3,-3)+cyl(8.9,h,-.01); n=np.linspace(0,2.,60); q=2*math.pi*n-.2; b=[mf.Manifold.sphere(.42,12).translate((r*math.cos(a),r*math.sin(a),float(z(np.array([k]))[0]))) for a,k in zip(q,n)]; return p-mf.Manifold.batch_boolean(b,mf.OpType.Add)
A=[M(thread(4.3),SK),ring(0,2,RED,0),ring(2,3.6,WIRE,0),ring(3.6,T,RED,0),M(cyl(13,3,top+.35),SK),M(cyl(8.9,4.3+3.,top-3.9),SK)]
D=[M(hold,SK),ring(0,.98,RED,-seat.DEEP),g['coil'](-seat.DEEP,1.05),M(seat.disc(),DISC,(0,0,.02)),M(seat.disc().rotate((0,0,150)),DISC,(0,0,top-.9)),M(cyl(13,3.,top+.1),SK)]
W,H=1000,1500; o=Image.new('RGB',(2*W+20,H),'white'); d=ImageDraw.Draw(o); box=[-8,8,-8,8,-3.4,top+3.6]
for i,(P,t,u,c) in enumerate(((A,'TOY WAY','twist the spring on a thread','#D81E1E'),(D,'OUR DISC','works like a washer','#0A7A3D'))):
    x=i*(W+20); o.paste(shot(P,box,W,1080,yaw=-40,elev=14),(x,190)); d.text((x+W/2,60),t,font=F(76),fill='black',anchor='mm'); d.text((x+W/2,135),u,font=F(44),fill='#333333',anchor='mm')
tag(d,W/2,1385,'Red rings are stuck: 4\nFree rings: less than 2 = fast shake',42,b='#D81E1E'); tag(d,W+20+W/2,1385,'Red rings are stuck: 2\nFree rings: almost 4 = slow nod',42); d.line((W+10,30,W+10,H-30),fill='#D0D4D8',width=4); o.save('projects/couple_remote_bag/renders/Toy-way-or-disc.jpg',quality=93)
