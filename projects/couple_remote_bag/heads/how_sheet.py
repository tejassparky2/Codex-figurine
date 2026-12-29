"""how_sheet.py : for the owner: the pieces of one wobble head, how they go together, and a cut through it -> renders/Wobble-how-it-goes-together.jpg"""
import sys; sys.path[:0]=['scripts','scripts/auto','projects/couple_remote_bag/heads']
import numpy as np, manifold3d as mf, pics, seat
from paint_bool import Paint
from PIL import Image, ImageDraw, ImageFont
F=lambda s: ImageFont.truetype('arialbd.ttf',s); x,y,zt=pics.S['m']; W,H=900,1500
def up(M,dz): return (M[0]+[0,0,dz],M[1],M[2])
body,neck,head=[pics.L('m_'+n) for n in ('body','neck','head')]; pl=pics.plug(x,y,zt); sp=pics.coil(x,y,zt)
top=body[0][body[1]].mean(1)[:,2]>70; bd=(body[0],body[1][top],body[2][top])
ex=pics.join([bd,up(neck,16),up(sp,30),up(pl,42),up(head,72)]); s=pics.studio(ex); a=s.shot(25,[8,48,-16,26,72,206],W,H,margin=.0,elev=6,fast=True)
P=Paint(); half=P.solid(mf.Manifold.cube((60,80,200)).translate((x,-40,0)),6); parts=[]
for v,f,l in (body,neck,head,pl): m=P.add(v,f,l)-half; q=P.out(m); parts.append((q[0],q[1],q[2]))
pics.pal.append('#E9C46A'); cut=pics.join(parts+[sp]); s=pics.studio(cut); b=s.shot(-90,[8,x+7,-16,27,74,136],W,H,margin=.0,elev=0,fast=True)
o=Image.new('RGB',(2*W+260,H+110),'white'); d=ImageDraw.Draw(o); X2=W+200; o.paste(a,(0,110)); o.paste(b,(X2,110)); d.text((30,28),'The pieces',fill='black',font=F(46)); d.text((X2+60,28),'Together, cut in half',fill='black',font=F(46))
def lab(px,py,tx,ty,s):
    f=F(32); b=d.multiline_textbbox((tx,ty),s,font=f,spacing=6); d.line([(px,py),(min(max(px,b[0]-12),b[2]+12),(b[1]+b[3])//2)],fill=(200,30,30),width=5); d.ellipse([px-9,py-9,px+9,py+9],fill=(200,30,30)); d.rectangle([b[0]-12,b[1]-10,b[2]+12,b[3]+12],fill='white',outline=(200,30,30),width=3); d.multiline_text((tx,ty),s,fill='black',font=f,spacing=6)
import json,os
for q in json.load(open(pics.D+'labels.json')) if os.path.exists(pics.D+'labels.json') else []: lab(*q)
o.save('projects/couple_remote_bag/renders/Wobble-how-it-goes-together.jpg',quality=93); print(o.size)
