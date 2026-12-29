"""now_steps.py : the next 4 steps drawn with the block as it stands on his floor (necks and one holder already in it) -> renders/Do-this-now.jpg"""
import sys, runpy; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, math, seat
from PIL import Image
g=runpy.run_path('projects/couple_remote_bag/heads/test_steps.py'); M,coil,arrow,shot,card,tag,dk,three,ball,F=[g[k] for k in ('M','coil','arrow','shot','card','tag','dk','three','ball','F')]
mv=lambda P,x,z:[(v+[x,0,z],f,l) for v,f,l in P]; B=three(0); X=19; Z=10.4; w,h=1000,1000
def c(P,box,n,t,yaw=0,elev=30): return card(shot(P,box,w,h-170,yaw=yaw,elev=elev),n,t,w,h)
a,da=c([coil(3,1.7),M(dk,2,(-9.5,0,4.0)),arrow((-25,0,4.5),(1,0,0),8.3,.7)],[-25,5,-5,5,1.5,30],1,'Open the LAST ring a little.\nPush the disc in above it',-30,24)
rim=[(X+5.35*math.cos(math.radians(q)),5.35*math.sin(math.radians(q))) for q in (110,180,250)]
b,db=c(B+[ball((X,0,Z+.1),1.7,.7)]+[ball((x,y,Z+.05),.62,.5) for x,y in rim],[8,29,-9,9,3,22],2,'Glue on the holder that sits\nin the block: 1 big + 3 tiny',0,42)
S=mv([coil(-seat.DEEP,1.05),M(dk,2,(0,0,.02))],X,Z)
e,de=c(B+S+[arrow((X-7.5,-2,Z+13),(.32,.05,-1),11.5,.7)],[-4,30,-9,9,0,37],3,'Put spring + disc on the glue.\nPress the disc 30 seconds',0,24)
S2=mv([coil(-seat.DEEP,1.05,1.7),M(dk,2,(0,0,.02))],X,Z); T=max(v[:,2].max() for v,_,_ in S2)
p,dp=c(B+S2+[arrow((X,0,T+1.5),(0,0,1),9,.8)],[-30,30,-9,9,0,T+11],4,'Wait 5 minutes. Hold the block\ndown and pull the spring UP',0,18)
o=Image.new('RGB',(2020,2020),'white'); [o.paste(q,((i%2)*1020,(i//2)*1020)) for i,q in enumerate((a,b,e,p))]; o.save('projects/couple_remote_bag/renders/Do-this-now.jpg',quality=93)
