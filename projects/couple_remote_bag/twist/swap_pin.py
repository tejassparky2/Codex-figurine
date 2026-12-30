"""swap_pin.py PHOTO_BED PHOTO_NECK OUT : 31 Dec 01:37, his head pin (dot) was on her spring; shows which one to take and where the old rim still stands."""
import sys; from PIL import Image,ImageDraw,ImageFont
f=lambda s:ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',s); k=1659/1500; R,G=(220,30,30),(0,140,60)
a=Image.open(sys.argv[2]).convert('RGB').crop([int(v*k) for v in(560,960,1160,1600)]); b=Image.open(sys.argv[1]).convert('RGB').crop([int(v*k) for v in(1010,330,1480,680)])
W=960; a=a.resize((W,int(a.height*W/a.width)),Image.LANCZOS); b=b.resize((W,int(b.height*W/b.width)),Image.LANCZOS); sa,sb=W/600,W/470
I=Image.new('RGB',(2*W+20,a.height+150),'white'); I.paste(a,(0,150)); I.paste(b,(W+20,150)); D=ImageDraw.Draw(I); A=lambda x,y:((x-560)*sa,(y-960)*sa+150); B=lambda x,y:((x-1010)*sb+W+20,(y-330)*sb+150)
def tag(x,y,t,c,s=38): b_=D.textbbox((0,0),t,font=f(s)); D.rounded_rectangle((x,y,x+b_[2]+28,y+s+22),12,fill=c); D.text((x+14,y+8),t,font=f(s),fill='white')
def ring(p,rx,ry,c): D.ellipse((p[0]-rx,p[1]-ry,p[0]+rx,p[1]+ry),outline=c,width=9)
def line(p,q,c): D.line((*p,*q),fill=c,width=8)
D.text((14,14),'1  WRONG PIN ON TOP: this is HIS',font=f(46),fill=R); D.text((14,76),'Unscrew it from the spring.',font=f(38),fill=(0,0,0)); D.text((W+34,14),'2  USE THIS ONE: HERS',font=f(46),fill=G); D.text((W+34,76),'No dot in the middle. Screw it on, two turns.',font=f(38),fill=(0,0,0))
ring(A(872,1058),225,92,R); p=A(690,1332); ring(p,62,62,R); tag(20,1034,'3  Old rim sticks out here.',R); tag(20,1100,'Cut it level, piece must sit flat.',R); line((p[0]-20,p[1]+58),(120,1034),R)
ring(B(1202,628),112,112,G); ring(B(1268,582),112,112,G); q=B(1122,592); ring(q,112,112,R); tag(W+30,502,'dot = HIS, not for her',R); tag(W+420,170,'no dot = HERS (2 of them)',G); r=B(1268,582); line((r[0],r[1]-112),(W+800,230),G)
y=150+b.height+40
for i,(t,c) in enumerate((('After that:',(0,0,0)),('4  Turn both marks to the front.',(0,0,0)),('5  Put her head on. No glue.',(0,0,0)),('6  Tap it and send me a video.',(0,0,0)))): D.text((W+40,y+i*66),t,font=f(44),fill=c)
I.save(sys.argv[3],quality=90); print(I.size)
