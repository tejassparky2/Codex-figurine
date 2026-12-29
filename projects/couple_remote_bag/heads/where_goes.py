"""where_goes.py : her figure taken apart: which glued part goes where in the end (real shapes) -> renders/Where-it-goes-in-the-end.jpg"""
import sys, runpy; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, manifold3d as mf, seat, pics
from PIL import Image, ImageDraw
g=runpy.run_path('projects/couple_remote_bag/heads/test_steps.py'); M,coil,arrow,card,tag,F=[g[k] for k in ('M','coil','arrow','card','tag','F')]
import quick_render as Q
pal=['#E6BAA8','#0E0E10','#FFFFFF','#01387B','#BB1E10','#7DB8E8','#4C4C50','#E02020']; X,Y,zt,sink=seat.SEATS['w']; up=lambda P,d:(P[0]+[0,0,d],P[1],P[2]); lab=lambda P,l:(P[0],P[1],np.full(len(P[2]),l))
c=coil(0,1.05); c=(c[0]+[X,Y,0],c[1],np.full(len(c[2]),6)); SP=c[0][:,2].max()
def parts(hh,hp,hd2,hs,hd1,hn): return [pics.L('w_body'),up(pics.L('w_neck'),hn),lab(M(seat.disc().rotate((0,0,-90)).translate((X,Y,zt+.02)),5),5) if hd1 is None else up(lab(M(seat.disc().rotate((0,0,-90)).translate((X,Y,zt+.02)),5),5),hd1),up(c,zt-seat.DEEP+hs),up(lab(M(seat.disc().rotate((180,0,0)).rotate((0,0,90)).translate((X,Y,zt+seat.FREE)),5),5),hd2),up(M(seat.plug(X,Y,zt),0),hp),up(pics.L('w_head'),hh)]
P=parts(92,41,34,31,24,14); V,Fc,L,n=[],[],[],0
for v,f,l in P: V.append(v); Fc.append(f+n); L.append(l); n+=len(v)
NUM=[(1,1225,1500,'Spring and disc\ninto the NECK',(880,1515)),(2,1225,1170,'Holder and disc on\nthe other end',(880,1155)),(3,300,1030,'Holder into\nthe HEAD',(724,1042)),(4,300,1640,'Neck into\nthe BODY',(724,1655))]
s=Q.Studio(np.vstack(V).astype('f4'),np.vstack(Fc),np.concatenate(L),pal,-1); W,H=1500,2150; im=s.shot(0,[-58,42,-20,20,52,209],W,H-150,elev=4,margin=.01,fast=True); o,d=card(im,'!','LATER, when heads and bodies are printed',W,H,top=150); 
def num(n,x,y,t,to): d.line([(x,y),to],fill='#0A7A3D',width=6); d.ellipse((to[0]-10,to[1]-10,to[0]+10,to[1]+10),fill='#0A7A3D'); tag(d,x,y,t,38); q=d.multiline_textbbox((x,y),t,font=F(38),anchor='mm',spacing=6,align='center'); d.ellipse((q[0]-96,y-38,q[0]-20,y+38),fill='#0A7A3D'); d.text((q[0]-58,y),str(n),font=F(50),fill='white',anchor='mm')
for a in NUM: num(*a)
o.save('projects/couple_remote_bag/renders/Where-it-goes-later.jpg',quality=93)
