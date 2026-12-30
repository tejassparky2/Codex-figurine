"""expand_steps.py : owner 30 Dec "Will take new spring from box please say me step by step with visual how to and what to for expanding i have 2 cutters" -> renders/Expand-spring-1.jpg / -2.jpg"""
import sys,math; OUT=sys.argv[1]; from PIL import Image,ImageDraw,ImageFont
f=lambda s:ImageFont.truetype('arialbd.ttf',s); G,RED,W='#0A7A3D','#E02020',1200
def card(h,n,t): o=Image.new('RGB',(W,h),'white'); d=ImageDraw.Draw(o); d.ellipse((24,24,134,134),fill=G); d.text((79,79),n,font=f(74),fill='white',anchor='mm'); d.multiline_text((165,79),t,font=f(50),fill='black',anchor='lm',spacing=8); d.rectangle((0,0,W-1,h-1),outline='#D0D4D8',width=3); return o,d
def tag(d,x,y,t,c=G,s=40): b=d.multiline_textbbox((x,y),t,font=f(s),anchor='mm',align='center'); d.rounded_rectangle((b[0]-12,b[1]-8,b[2]+12,b[3]+12),10,fill='white',outline=c,width=5); d.multiline_text((x,y),t,font=f(s),fill='black',anchor='mm',align='center')
def arr(d,p,q,wd=20,c=RED): d.line((*p,*q),fill=c,width=wd); L=math.hypot(q[0]-p[0],q[1]-p[1]); u=((q[0]-p[0])/L,(q[1]-p[1])/L); n=(-u[1],u[0]); s=wd*1.6; d.polygon([(q[0]+u[0]*wd*2.2,q[1]+u[1]*wd*2.2),(q[0]+n[0]*s,q[1]+n[1]*s),(q[0]-n[0]*s,q[1]-n[1]*s)],fill=c)
def spring(d,x0,x1,y,n=10,h=170,w=11,hooks=False,cols=None):       # side view, n rings
    p=(x1-x0)/n
    for i in range(n): d.line((x0+(i+.5)*p,y-h/2,x0+(i+1)*p,y+h/2),fill='#A9AEB4',width=w)
    for i in range(n+1): c=(cols or {}).get(i,'#2B2F34'); d.line((x0+i*p,y+h/2,x0+min(i+.5,n)*p,y-h/2),fill=c,width=w+1)
    if hooks: d.arc((x0-125,y-62,x0+5,y+68),40,320,fill='#2B2F34',width=w); d.arc((x1-5,y-62,x1+125,y+68),220,140,fill='#2B2F34',width=w)
def cutter(o,tip,ang,closed=True,red=False,s=1.):                    # tool pointing at tip; ang = way the handles go (degrees, 90 = down in the picture)
    k=Image.new('RGBA',(1000,1000)); d=ImageDraw.Draw(k); g=0 if closed else 26; c='#C62828' if red else '#17181A'
    for m in(-1,1): d.polygon([(500,500+m*g),(500+150,500+m*(g+8)),(500+165,500+m*62),(500+120,500+m*58)],fill='#5B6168'); d.line([(660,500+m*30),(760,500+m*66),(960,500+m*(92 if closed else 150))],fill=c,width=46,joint='curve')
    d.ellipse((640,465,710,535),fill='#C9CDD2',outline='#30343A',width=5); k=k.resize((int(1000*s),)*2,Image.LANCZOS).rotate(-ang,resample=Image.BICUBIC); o.paste(k,(int(tip[0]-500*s),int(tip[1]-500*s)),k)
def ruler(d,x0,y,cm,n): 
    d.rectangle((x0-30,y,x0+n*cm+30,y+70),fill='#E9ECF2',outline='#9AA0A6',width=3)
    for i in range(n*10+1): L=34 if i%10==0 else 24 if i%5==0 else 15; d.line((x0+i*cm/10,y,x0+i*cm/10,y+L),fill='black',width=3)
    for i in range(n+1): d.text((x0+i*cm,y+52),str(i),font=f(30),fill='black',anchor='mm')
C=[]
k=Image.open('docs/owner_photos_local_spring_kit_crop_2026-12-29.jpg'); o,d=card(170+560,'1','Take one spring from this box:\nlabel 8 x 28.5, thin, with 2 hooks'); q=k.crop((400,300,900,533)).resize((W,560),Image.LANCZOS); o.paste(q,(0,170)); sc=W/500; d.rounded_rectangle(((524-400)*sc,(345-300)*sc+170,(722-400)*sc,(531-300)*sc+170),24,outline=RED,width=11); d.rectangle((0,0,W-1,729),outline='#D0D4D8',width=3); C.append(o)
o,d=card(640,'2','Cut off both hooks. Do NOT pull or\nbend the spring while you cut'); spring(d,330,870,400,26,w=9,hooks=True); [d.line((x,275,x,525),fill=RED,width=9) for x in(318,884)]; tag(d,210,560,'hook: away',RED); tag(d,990,560,'hook: away',RED); C.append(o)
o,d=card(760,'3','Count 10 rings, cut there.\nOne spring gives you 2 pieces'); spring(d,150,1050,420,26,w=12,cols={}); p=900/26
for i in range(10): d.text((150+(i+.6)*p,300),str(i+1),font=f(26),fill=G,anchor='mm'); d.text((150+(i+10.6)*p,300),str(i+1),font=f(26),fill='#2F7DD1',anchor='mm')
[d.line((150+j*p-2,275,150+j*p-2,540),fill=RED,width=9) for j in(10,20)]; tag(d,150+5*p,590,'piece 1: 10 rings',G,34); tag(d,150+15*p,590,'piece 2: 10 rings','#2F7DD1',34); tag(d,150+23*p,590,'rest',RED,34); d.text((600,700),'Cut only ONE wire at the red line',font=f(42),fill='black',anchor='mm'); C.append(o)
o,d=card(900,'4','Keep both cutters CLOSED. Put the tips\nbehind the LAST ring on each side'); spring(d,430,770,430,10,h=230,w=15,cols={0:G,10:G}); cutter(o,(462,400),100,True,False,.62); cutter(o,(738,400),80,True,True,.62); d=ImageDraw.Draw(o); tag(d,190,330,'last ring',G); arr(d,(290,345),(395,380),12,G); tag(d,1010,330,'last ring',G); arr(d,(910,345),(805,380),12,G); d.text((600,850),'Like a hook. Never squeeze, or you cut the wire',font=f(42),fill=RED,anchor='mm'); C.append(o)
o,d=card(1130,'5','Pull slowly and STRAIGHT along the tape\nto 2.5 cm. Then let go'); cm=230; x0=190; spring(d,x0,x0+2.5*cm,370,10,h=170,w=11,cols={0:G,10:G}); arr(d,(x0-20,370),(x0-90,370)); arr(d,(x0+2.5*cm+20,370),(x0+2.5*cm+100,370)); ruler(d,x0,480,cm,4); d.text((x0+2.5*cm+230,420),'2.5 cm\nwhile you pull',font=f(38),fill='black',anchor='mm',align='center')
d.line((40,610,W-40,610),fill='#D0D4D8',width=3); d.text((600,660),'After letting go: how long is it now?',font=f(46),fill='black',anchor='mm'); spring(d,x0,x0+.6*cm,790,10,h=170,w=9); ruler(d,x0,895,cm,4); d.text((x0+1.9*cm+90,790),'still short:\ngo to step 6',font=f(42),fill='black',anchor='mm',align='center'); d.text((600,1065),'Measure the spring lying free, not held',font=f(42),fill=G,anchor='mm'); C.append(o)
o,d=card(860,'6','Again, each time only 3 mm further.\nLet go and measure every time'); y=270
for a,b in(('2.8','pull'),('3.1','pull'),('3.4','pull'),('3.7','and so on')): v=float(a); d.text((70,y),f'{a} cm',font=f(46),fill='black',anchor='lm'); spring(d,290,290+v*170,y,10,h=90,w=8); arr(d,(300+v*170+10,y),(300+v*170+60,y),14); y+=125
d.text((70,735),'and so on, until step 7',font=f(38),fill='#555',anchor='lm'); d.text((600,800),'When it stays 1.1 cm: only 1 mm further each time',font=f(42),fill=RED,anchor='mm'); C.append(o)
o,d=card(640,'7','STOP when it stays 1.3 cm by itself'); spring(d,330,330+1.3*cm,330,10,h=170,w=11); ruler(d,330,440,cm,3); d.line((330+1.3*cm,215,330+1.3*cm,440),fill=G,width=8); d.text((345+1.3*cm,235),'1.3',font=f(50),fill=G,anchor='lm'); d.text((600,590),'Too long can not be pushed back: take piece 2',font=f(42),fill=RED,anchor='mm'); C.append(o)
o,d=card(820,'8','Stand it on the table. Leaning? Bend the\nlast ring flat with the cutter tips')
def up(cx,y0,y1,l=0,til=0): 
    n=9
    for i in range(n+1): q=i/n; x=cx+l*q; y=y0+(y1-y0)*q; d.line((x-95,y+10+til*(i in(0,)),x+95,y-10),fill='#2B2F34',width=11)
for cx,l,t,c in((330,110,'wrong: leans',RED),(850,0,'right: straight',G)): up(cx,630,330,l,46 if l else 0); d.rectangle((cx-200,656,cx+240,676),fill='#B9BDC4'); d.text((cx+20,740),t,font=f(44),fill=c,anchor='mm')
C.append(o)
for nm,L in(('1',C[:4]),('2',C[4:])):
    z=Image.new('RGB',(W,sum(x.height+20 for x in L)),'white'); y=0
    for x in L: z.paste(x,(0,y)); y+=x.height+20
    z.save(f'projects/couple_remote_bag/renders/Expand-spring-{nm}.jpg',quality=90); z.resize((int(W*.6),int(z.height*.6)),Image.LANCZOS).save(OUT+nm+'.jpg'); print(z.size)
