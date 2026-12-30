"""cut_here.py : owner 30 Dec "What to cut?" (2 photos) -> renders/Cut-here.jpg: the one lump to cut, what stays, the paper check (photos local only)."""
import math; from PIL import Image,ImageDraw,ImageFont,ImageOps
f=lambda s:ImageFont.truetype('arialbd.ttf',s); G,RED,Y='#0A7A3D','#FF1F1F','#FFE27A'; w,h=1000,1170; K=1659/1500
op=lambda c:ImageOps.exif_transpose(Image.open(f'docs/owner_photos_local_her_neck_{c}_2026-12-30.jpg')).convert('RGB'); a,b=op('b'),op('c')
def card(src,box,n,t):                                     # box in the 1500 x 2000 view of the photo
    x0,y0,x1,y1=box; im=src.crop([int(v*K) for v in box]).resize((1000,1000),Image.LANCZOS); o=Image.new('RGB',(w,h),'white'); o.paste(im,(0,170)); d=ImageDraw.Draw(o); d.ellipse((24,24,134,134),fill=G); d.text((79,79),n,font=f(74),fill='white',anchor='mm'); d.multiline_text((160,79),t,font=f(47),fill='black',anchor='lm',spacing=8); d.rectangle((0,0,w-1,h-1),outline='#D0D4D8',width=3); s=1000/(x1-x0); return o,d,(lambda x,y:((x-x0)*s,(y-y0)*s+170))
def tag(d,x,y,t,c=G,s=38): q=d.multiline_textbbox((x,y),t,font=f(s),anchor='mm',align='center'); d.rounded_rectangle((q[0]-14,q[1]-10,q[2]+14,q[3]+12),12,fill='white',outline=c,width=5); d.multiline_text((x,y),t,font=f(s),fill='black',anchor='mm',align='center')
def arr(d,p,q,c=RED,wd=16): d.line((*p,*q),fill=c,width=wd); L=math.hypot(q[0]-p[0],q[1]-p[1]); u=((q[0]-p[0])/L,(q[1]-p[1])/L); n=(-u[1],u[0]); s=wd*1.7; d.polygon([(q[0]+u[0]*wd*2.2,q[1]+u[1]*wd*2.2),(q[0]+n[0]*s,q[1]+n[1]*s),(q[0]-n[0]*s,q[1]-n[1]*s)],fill=c)
def ring(d,p,r): d.ellipse((p[0]-r,p[1]-r,p[0]+r,p[1]+r),outline=RED,width=9)
A,d,T=card(a,(0,640,900,1540),'1','Cut only this small white dot,\nbetween chin and neck'); ring(d,T(292,1143),44); x,y=T(292,1143); arr(d,(x-150,y+230),(x-52,y+72)); tag(d,x-120,y+285,'cut this',RED)
B,d,T=card(a,(170,960,470,1260),'2','Close up. Slide the knife tip\nflat along the neck'); x,y=T(292,1143); ring(d,(x,y),70); arr(d,(x+30,y+280),(x+4,y+120),RED,18); tag(d,x+185,y+325,'knife from below',RED); tag(d,*T(372,1022),'skin part: keep'); tag(d,*T(405,1130),'neck: keep')
C,d,T=card(b,(360,1500,860,2000),'3','Then a paper strip must pass\nbetween head and neck all round'); p=[T(*q) for q in((560,1800),(610,1700),(650,1712),(600,1812))]
q0,q1=T(668,1775),T(622,1693); d.line((*q0,*q1),fill=Y,width=46); arr(d,(q0[0]+95,q0[1]+10),(q1[0]+95,q1[1]+30),RED,14); tag(d,q0[0]+20,q0[1]+70,'paper strip')
o=Image.new('RGB',(w,3*h+40),'white'); [o.paste(i,(0,n*(h+20))) for n,i in enumerate((A,B,C))]; o.save('projects/couple_remote_bag/renders/Cut-here.jpg',quality=92); print(o.size)
