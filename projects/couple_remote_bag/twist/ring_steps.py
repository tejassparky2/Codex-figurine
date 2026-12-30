"""ring_steps.py OUT : "Mistakenly cutted this" -> renders/New-neck-ring.jpg: what is still good, what to trim, how the new rim goes on"""
import sys; OUT=sys.argv[1]; sys.path[:0]=['scripts','projects/couple_remote_bag/heads','projects/couple_remote_bag/twist']; import runpy,math,numpy as np; from PIL import Image,ImageDraw,ImageOps
sys.argv=['x',OUT]; O=runpy.run_path('projects/couple_remote_bag/twist/expand_steps.py',run_name='x'); card,tag,arr,f,G,RED=[O[k] for k in('card','tag','arr','f','G','RED')]; W=1200
from touch_where_lib import *; import quick_render as Q,twist as t,pins as p,neck_ring as r; Q.whiten(); x,y,zt,_=seat.SEATS['w']; pl=zt+1; PAL=['#E6BAA8','#0E0E10','#FFFFFF','#01387B','#BB1D11','#8F9399','#F07A1E','#35C46A']
def msh(m,c): u=m.to_mesh(); return np.asarray(u.vert_properties[:,:3]),np.asarray(u.tri_verts),np.full(len(u.tri_verts),c)
def L(n): z=np.load(D+n+'.npz'); return z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int)
def coil(dz=0):
    n=13; a=np.linspace(0,2*math.pi*n,1400); u=a/(2*math.pi); z=np.where(u<3,u*.5,np.where(u<10,1.5+(u-3)*2.,15.5+(u-10)*.5)); X=np.c_[x+3.62*np.cos(a),y+3.62*np.sin(a),pl+p.BASE+.28+z+dz]; T=np.gradient(X,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; A=np.cross(T,[.3,.2,1.]); A/=np.linalg.norm(A,axis=1)[:,None]; B2=np.cross(T,A); b=np.linspace(0,2*np.pi,8,endpoint=False); V=(X[:,None]+.26*(np.cos(b)[:,None]*A[:,None]+np.sin(b)[:,None]*B2[:,None])).reshape(-1,3); i=np.arange(len(X)-1)[:,None]*8; j=np.arange(8); q=(j+1)%8; F=np.concatenate([np.stack([i+j,i+q,i+8+q],-1).reshape(-1,3),np.stack([i+j,i+8+q,i+8+j],-1).reshape(-1,3)]); return V,F,np.full(len(F),5)
def shot(P,box,yaw=0,el=30,h=760): V=np.vstack([q[0] for q in P]); o=np.cumsum([0]+[len(q[0]) for q in P]); F=np.vstack([q[1]+o[i] for i,q in enumerate(P)]); return Q.Studio(V.astype('f4'),F,np.concatenate([q[2] for q in P]),PAL,-1).shot(yaw,box,1200,h,elev=el,margin=.02,fast=True)
body=L('w_body_u2'); nk=msh(r.cutneck(N['w'],x,y,zt)+seat.disc().translate((x,y,zt)),0); pn=p.pin(6.7).translate((x,y,pl)); rg=r.ring().translate((x,y,pl)); bx=[x-15,x+15,y-14,y+14,67,97]; C=[]
def done(o): d=ImageDraw.Draw(o); d.rectangle((0,0,W-1,o.height-1),outline='#D0D4D8',width=3); C.append(o); return d
ph=ImageOps.exif_transpose(Image.open('docs/owner_circles_local_her_neck_ring_cut_2026-12-30.jpg')).convert('RGB'); k=ph.width/1500; a=(700,610,1090,870); T=lambda u,v:((u-a[0])*W/(a[2]-a[0]),(v-a[1])*W/(a[2]-a[0])+168)
o,d=card(168+800+100,'1','The round plate inside is still good.\nCut the thin wall all round, down to it'); o.paste(ph.crop([int(q*k) for q in a]).resize((W,800),Image.LANCZOS),(0,168)); d=done(o)
c=T(880,738); d.ellipse((c[0]-190,c[1]-150,c[0]+190,c[1]+150),outline=G,width=9); tag(d,c[0],c[1],'keep this plate',G,38)
for u,v,s,e in((994,718,(1140,610),None),(782,770,(90,860),None)): pass
arr(d,(1090,330),(T(985,722)[0]+15,T(985,722)[1]-10),16); arr(d,(90,430),(T(780,745)[0]-5,T(780,745)[1]-15),16); tag(d,1060,1018,'cut this wall',RED,38); tag(d,190,1018,'cut this wall',RED,38)
o,d=card(168+760,'2','Super glue gel on the plate.\nPress the new pin on it (orange here only)'); o.paste(shot([body,nk,msh(pn.translate((0,0,5)),6)],bx),(0,168)); d=done(o); arr(d,(300,330),(300,520),16)
o,d=card(168+760,'3','Push the spring on the pin.\nGel only round the lowest tight rings'); o.paste(shot([body,nk,msh(pn,6),coil()],bx),(0,168)); done(o)
o,d=card(168+760,'4','Slide the new neck ring down over\nthe spring, a little gel under it'); o.paste(shot([body,nk,msh(pn,6),coil(),msh(rg.translate((0,0,9)),0)],bx),(0,168)); d=done(o); arr(d,(300,330),(300,520),16)
o,d=card(168+760,'5','Done: her neck looks whole again'); o.paste(shot([body,nk,msh(pn,6),coil(),msh(rg,0)],bx),(0,168)); done(o)
Z=Image.new('RGB',(W,sum(q.height+20 for q in C)),'white'); yy=0
for q in C: Z.paste(q,(0,yy)); yy+=q.height+20
Z.save('projects/couple_remote_bag/renders/New-neck-ring.jpg',quality=90); Z.resize((620,int(Z.height*620/W))).save(OUT); print(Z.size)
