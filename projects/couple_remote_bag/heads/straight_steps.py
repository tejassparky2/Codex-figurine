"""straight_steps.py : owner 30 Dec "The neck and spring seems bent not straight" : on HIS photo: how far it leans, which way to bend, how it looks when right -> renders/Straighten-spring.jpg (local picture, his photo in it)"""
import sys, runpy, math; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, manifold3d as mf, seat, pics
from PIL import Image, ImageDraw
g=runpy.run_path('projects/couple_remote_bag/heads/test_steps.py'); M,coil,arrow,card,tag,F,cyl=[g[k] for k in ('M','coil','arrow','card','tag','F','cyl')]
import quick_render as Q
pal=['#E6BAA8','#0E0E10','#FFFFFF','#01387B','#BB1E10','#7DB8E8','#4C4C50','#E02020','#18B050']; X,Y,zt,_=seat.SEATS['w']; w,h=1000,1050; H=2.2
lab=lambda P,l:(P[0],P[1],np.full(len(P[2]),l)); mv=lambda P,x=0,y=0,z=0:(P[0]+[x,y,z],P[1],P[2])
def shot(P,box,yaw=0,elev=10):
    V,Fc,L,n=[],[],[],0
    for v,f,l in P: V.append(v); Fc.append(f+n); L.append(l); n+=len(v)
    return Q.Studio(np.vstack(V).astype('f4'),np.vstack(Fc),np.concatenate(L),pal,-1).shot(yaw,box,w,h-170,elev=elev,margin=.02,fast=True)
i=Image.open('docs/owner_circles_local_spring_leans2_2026-12-30.jpg').convert('RGB'); k=i.size[0]/1500
def photo():                                        # his photo, neck in the middle
    x0,y0,x1,y1=[int(q*k) for q in (430,740,962,1208)]; return i.crop((x0,y0,x1,y1)).resize((w,h-170),Image.LANCZOS),lambda x,y:((x-430)*w/532,(y-740)*(h-170)/468+170)
def dash(d,a,b,c): n=22; [d.line((a[0]+(b[0]-a[0])*t/n,a[1]+(b[1]-a[1])*t/n,a[0]+(b[0]-a[0])*(t+.6)/n,a[1]+(b[1]-a[1])*(t+.6)/n),fill=c,width=8) for t in range(n)]
def arr(d,a,b,c='#E02020',wd=22): d.line((*a,*b),fill=c,width=wd); u=np.array(b)-a; u=u/np.linalg.norm(u); n=np.array([-u[1],u[0]]); e=np.array(b)+u*45; d.polygon([tuple(e),tuple(np.array(b)+n*38),tuple(np.array(b)-n*38)],fill=c)
ph,T=photo(); a,da=card(ph,1,'The neck is straight. The SPRING\nleans left, about 13 degrees',w,h); dash(da,T(697,1190),T(697,770),'#18B050'); p,q=T(548,922),T(780,868); da.line((*p,*q),fill='#E02020',width=9); tag(da,250,1000,'Green = straight',34)
ph,T=photo(); b,db=card(ph,2,'Hold the neck. Push the holder\nRIGHT, past straight. Let go',w,h); arr(db,T(560,825),T(835,825)); dash(db,T(697,1190),T(697,770),'#18B050'); tag(db,500,1000,'Repeat with a little more until it stands',34)
body,neck=[pics.L('w_'+n) for n in ('body','neck')]; S=lab(coil(-seat.DEEP,1.05),6); hold=(cyl(seat.PD-.5,.25,0,seat.PD)+cyl(seat.PD,H-.25,.24)).rotate((180,0,0)).translate((0,0,H)); at=lambda P,z:mv(P,X,Y,z); top=S[0][:,2].max(); st=[body,neck,at(S,zt),at(lab(M(seat.disc().rotate((180,0,0)),5),5),zt+top-.6),at(M(hold,0),zt+top-.58)]
c1,d1=card(shot(st,[X-14,X+14,Y-14,Y+14,zt-6,zt+28],0,4),3,'RIGHT: both sides equally high,\nseen from the front',w,h); c2,d2=card(shot(st,[X-14,X+14,Y-14,Y+14,zt-6,zt+28],90,4),4,'... and from the side.\nThen glue the cap and the head',w,h)
o=Image.new('RGB',(2020,2*h+20),'white'); [o.paste(q,((n%2)*1020,(n//2)*(h+20))) for n,q in enumerate((a,b,c1,c2))]; o.save('projects/couple_remote_bag/renders/Straighten-spring.jpg',quality=92); print(o.size)
