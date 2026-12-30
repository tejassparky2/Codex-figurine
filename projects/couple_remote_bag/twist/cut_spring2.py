"""cut_spring2.py : owner 30 Dec "Cuttes" (one cut made: 10 tight + a loose end | 9-10 tight + 4 open) -> renders/Cut-spring-2.jpg: the last two cuts on his photo"""
import sys; OUT=sys.argv[1]; import runpy; from PIL import Image,ImageDraw,ImageOps
sys.argv=['x',OUT]; O=runpy.run_path('projects/couple_remote_bag/twist/open_steps.py',run_name='x'); card,f,G,RED=[O[k] for k in('card','f','G','RED')]
i=ImageOps.exif_transpose(Image.open('docs/owner_photos_local_spring_cut2_2026-12-30.jpg')).convert('RGB'); k=i.width/1500
def crop(b,H): c=i.crop([int(v*k) for v in b]); return c.resize((1500,H),Image.LANCZOS)
def lab(d,x,y,t,cc): b=d.multiline_textbbox((x,y),t,font=f(44),anchor='mm',align='center'); d.rounded_rectangle((b[0]-12,b[1]-8,b[2]+12,b[3]+12),10,fill='white',outline=cc,width=5); d.multiline_text((x,y),t,font=f(44),fill='black',anchor='mm',align='center')
def T(b,H,x,y): X,Y=560+x/4,1230+y/4; return((X-b[0])/(b[2]-b[0])*1500,(Y-b[1])/(b[3]-b[1])*H+170)       # x, y = the 4x look at the photo
b1=(590,1240,870,1420); H1=964; A,d=card(170+H1,'1','Top piece: cut the loose end off.\n10 tight rings stay'); A.paste(crop(b1,H1),(0,170)); d.line((*T(b1,H1,722,110),*T(b1,H1,742,640)),fill=RED,width=13); lab(d,480,1075,'keep: spring 1, 10 rings',G); lab(d,1240,1075,'away',RED)
b2=(570,1530,810,1690); H2=1000; B,d=card(170+H2,'2','Bottom piece: cut in the gap.\nThe tight left side stays'); B.paste(crop(b2,H2),(0,170)); d.line((*T(b2,H2,535,1255),*T(b2,H2,583,1760)),fill=RED,width=13); lab(d,400,1105,'keep: spring 2, 9 to 10 rings',G); lab(d,1180,1105,'away: open rings',RED)
o=Image.new('RGB',(1500,A.height+B.height+20),'white'); o.paste(A,(0,0)); o.paste(B,(0,A.height+20)); o.save('projects/couple_remote_bag/renders/Cut-spring-2.jpg',quality=90); o.resize((900,int(o.height*.6))).save(OUT); print(o.size)
