"""cut_wall.py PHOTO_FROM_ABOVE OUT : 31 Dec 01:42-01:44 "It's not fitting her neck".  Seen from above: her old round plate is GONE (the track for the old wire is open), the old wall stands about 2 mm over the floor at the back, less in front.
The new piece is flat and as wide as the whole neck: a spare round plate goes in first (1 mm), then everything higher than the plate is cut."""
import sys,math; from PIL import Image,ImageDraw,ImageFont
f=lambda s:ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',s); k=1659/1500; O=(240,122,30); SK=(232,190,170); PL=(120,170,225); R=(215,30,30); G=(0,140,60); B=(25,95,200); GR=(90,90,90); BK=(0,0,0)
W,H=900,660; I=Image.new('RGB',(2*W+20,2*(H+130)+20),'white'); D=ImageDraw.Draw(I)
def head(i,a,b,c=BK): X,Y=(i%2)*(W+20),(i//2)*(H+150); D.rectangle((X,Y,X+W,Y+H+130),outline='#BBBBBB',width=3); D.ellipse((X+10,Y+12,X+84,Y+86),fill=R); D.text((X+47,Y+49),str(i+1),font=f(50),fill='white',anchor='mm'); D.text((X+100,Y+10),a,font=f(38),fill=c); D.text((X+100,Y+58),b,font=f(33),fill=(60,60,60)); return X,Y+110
def arrow(p,q,c=R,w=12): D.line((*p,*q),fill=c,width=w); an=math.atan2(q[1]-p[1],q[0]-p[0]); D.polygon([q]+[(q[0]-38*math.cos(an+z),q[1]-38*math.sin(an+z)) for z in(.45,-.45)],fill=c)
def tag(x,y,t,c,s=32): w=D.textlength(t,font=f(s)); D.rounded_rectangle((x,y,x+w+26,y+s+20),10,fill=c); D.text((x+13,y+8),t,font=f(s),fill='white')
# 1 : his photo from above
X,Y=head(0,'The round plate fell out of her neck.','Put a spare round plate into the hole (blue).',B); s=H/600; a=Image.open(sys.argv[1]).convert('RGB').crop([int(v*k) for v in(310,1040,310+(W-6)/s,1640)]).resize((W-6,H),Image.LANCZOS).convert('RGBA')
q=lambda x,y:(((x*540/1500+450)-310)*s,((y*540/1500+1060)-1040)*s); ov=Image.new('RGBA',a.size,(0,0,0,0)); d=ImageDraw.Draw(ov); cx,cy=q(768,645); r=5.6*88*540/1500*s; d.ellipse((cx-r,cy-r*.97,cx+r,cy+r*.97),fill=(*PL,175),outline=(*B,255),width=6)
ox,oy=q(757,655); arc=lambda rr,t0,t1:[(ox+rr*88*.36*s*math.cos(math.radians(t)),oy+.97*rr*88*.36*s*math.sin(math.radians(t))) for t in range(t0,t1+1,4)]; d.polygon(arc(6.95,120,344)+arc(5.75,120,344)[::-1],fill=(*O,205))
for x,y in((185,385),(125,600)): u,v=q(x,y); d.ellipse((u-30,v-30,u+30,v+30),outline=(*R,255),width=7)
I.paste(Image.alpha_composite(a,ov).convert('RGB'),(X+3,Y+18)); D.text((X+3+cx,Y+18+cy),'plate',font=f(44),fill='white',anchor='mm'); tag(X+16,Y+30,'orange = old wall, too high',O); tag(X+16,Y+H-50,'red = loose bits, cut off',R); tag(X+W-250,Y+H-50,'FRONT',(60,60,60))
m=46
def neck(X,Y,h,plate=True):
    b=Y+H-20; c=X+W/2; t=b-3.4*m; D.rectangle((c-6.7*m,t,c+6.7*m,b),fill=SK,outline=GR,width=3)
    for g in(-1,1):
        x0,x1=sorted((c+g*5.8*m,c+g*6.7*m)); D.rectangle((x0,t-min(h,.92)*m,x1,t+3),fill=SK,outline=GR,width=3)
        if h>1: D.rectangle((x0,t-h*m,x1,t-.95*m),fill=O,outline=GR,width=3)
    if plate: D.rectangle((c-5.6*m,t-1.0*m,c+5.6*m,t),fill=PL,outline=GR,width=3); D.text((c,t-.5*m),'round plate (spare)',font=f(33),fill=BK,anchor='mm')
    return c,t
X,Y=head(1,'Cut the wall down to the plate.','Cutter flat on the plate, small bites, all round.'); c,t=neck(X,Y,2.2); D.text((c,t-4.6*m),'cut only the orange',font=f(42),fill=O,anchor='mm')
for g in(-1,1): arrow((c+g*4.2*m,t-4.1*m),(c+g*6.1*m,t-2.5*m)); x=c+g*6.25*m; D.line((x-1.5*m,t-.97*m,x+1.5*m,t-.97*m),fill=R,width=7)
X,Y=head(2,'Check: lay a ruler or blade across.','It must lie on the PLATE. Nothing higher.'); c,t=neck(X,Y,.9); D.rectangle((c-8.7*m,t-1.8*m,c+8.7*m,t-1.05*m),fill=(180,184,190),outline=GR,width=3); D.text((c,t-1.42*m),'ruler',font=f(28),fill=BK,anchor='mm'); D.text((c,t-4*m),'flat all round',font=f(46),fill=G,anchor='mm')
X,Y=head(3,'New neck piece sits flat, no rocking.','Mark to the front. Then her head. No glue yet.',G); c,t=neck(X,Y,.9); D.rectangle((c-6.7*m,t-3.7*m,c+6.7*m,t-1.03*m),fill=(250,222,206),outline=GR,width=4); D.text((c,t-2.4*m),'new neck piece',font=f(38),fill=BK,anchor='mm')
I.save(sys.argv[2],quality=90); print(I.size)
