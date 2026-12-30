"""how_holds.py : owner 30 Dec "How it holds ?" -> renders/How-it-holds.jpg : the pin joint in the neck cut open, five numbered reasons"""
import sys,math; OUT=sys.argv[1]; sys.path[:0]=['scripts','projects/couple_remote_bag/heads','projects/couple_remote_bag/twist']; import runpy,numpy as np; from PIL import Image,ImageDraw
sys.argv=['x',OUT]; O=runpy.run_path('projects/couple_remote_bag/twist/hold_steps.py',run_name='x'); msh,tube,f,G,RED,arr=[O[k] for k in('msh','tube','f','G','RED','arr')]; import quick_render as Q,twist as t,pins as p; M,cyl=t.M,t.cyl; W=1200
cut=lambda m:m.trim_by_plane((0,1,0),0); pin=M.rotate(p.pin(6.7),(0,0,-20)); z=p.BASE                    # wire hole turned to the right, into the cut
plate=cyl(11.2,1.,-1.02); neck=cyl(13.4,7.6,-4.)-cyl(11.6,9,-1.03); gel=cyl(8.25,1.35,z+.04)-cyl(6.72,9,-1)
def ringhalf(k): a=np.linspace(0,math.pi,60); h=z+.27+k*.47; return tube(np.c_[3.62*np.cos(a),3.62*np.sin(a),h+.235*a/math.pi],.235,1)
def openw(): a=np.linspace(2*math.pi*3-.0,2*math.pi*5.6,400); h=z+.27+3*.47+(a-6*math.pi)/(2*math.pi)*2.; X=np.c_[3.62*np.cos(a),3.62*np.sin(a),h]; return tube(X,.235,1)
tail=tube(np.c_[np.full(14,3.62),np.full(14,.02),np.linspace(z-1.25,z+.27,14)],.235,1)
P=[msh(cut(neck),4),msh(cut(plate),3),msh(cut(pin),0),msh(cut(gel),2),tail,openw()]+[ringhalf(k) for k in range(3)]
V=np.vstack([q[0] for q in P]); o=np.cumsum([0]+[len(q[0]) for q in P]); F=np.vstack([q[1]+o[i] for i,q in enumerate(P)]); r=Q.Studio(V.astype('f4'),F,np.concatenate([q[2] for q in P]),['#F07A1E','#2B2F34','#58B4F0','#A9A9AE','#E9C9B6'],-1).shot(0,[-8.6,8.6,-9,9,-3.4,9.],W,900,elev=9,margin=.0,fast=True)
im=Image.new('RGB',(W,150+900+470),'white'); im.paste(r,(0,150)); d=ImageDraw.Draw(im); d.text((W/2,50),'The joint in the neck, cut open',font=f(58),fill='black',anchor='mm'); d.text((W/2,112),'(in the head: the same pin, upside down)',font=f(38),fill='#555',anchor='mm')
for x in(276,924):
    for y in(773,731,689): d.ellipse((x-21,y-21,x+21,y+21),fill='#2B2F34',outline='#6B7178',width=3)      # the 3 tight rings, cut
def num(n,x,y,X,Y): d.line((x,y,X,Y),fill=RED,width=8); d.ellipse((X-9,Y-9,X+9,Y+9),fill=RED); d.ellipse((x-40,y-40,x+40,y+40),fill=RED,outline='white',width=5); d.text((x,y),n,font=f(50),fill='white',anchor='mm')
num('1',150,520,268,690); num('2',1050,470,915,603); num('3',1110,985,926,880); num('4',60,700,236,745); num('5',420,1010,420,935)
y=1090
for n,q in(('1','3 tight rings grip the pin like a rubber band'),('2','Lip: the pin is wider here, the rings are caught'),('3','Wire end sits in a hole: the spring can not turn'),('4','Super glue gel (blue) locks the 3 rings'),('5','Pin foot glued flat on the old plate')): d.ellipse((40,y-32,104,y+32),fill=RED); d.text((72,y),n,font=f(42),fill='white',anchor='mm'); d.text((130,y),q,font=f(43),fill='black',anchor='lm'); y+=86
im.save('projects/couple_remote_bag/renders/How-it-holds.jpg',quality=92); im.resize((900,1140)).save(OUT)
