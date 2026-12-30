"""open_steps.py : owner 30 Dec "Expanded" (spring pulled open to 4 mm a ring) -> renders/Spring-length.jpg (local, his photo in it)"""
import sys; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']; import runpy; from PIL import Image,ImageDraw
L=runpy.run_path('projects/couple_remote_bag/heads/lean_back_steps.py',run_name='x'); f=L['f']; G,RED='#0A7A3D','#FF1F1F'
def card(h,n,t,c=G): o=Image.new('RGB',(1500,h),'white'); d=ImageDraw.Draw(o); d.ellipse((24,24,134,134),fill=c); d.text((79,79),n,font=f(74),fill='white',anchor='mm'); d.multiline_text((165,79),t,font=f(52),fill='black',anchor='lm',spacing=8); d.rectangle((0,0,1499,h-1),outline='#D0D4D8',width=3); return o,d
def spr(d,x0,x1,y,n,h=190,w=9): p=(x1-x0)/n; [d.ellipse((x0+i*p-17,y-h/2,x0+i*p+17,y+h/2),outline='#30343A',width=w) for i in range(n+1)]
def dim(d,x0,x1,y,t,c): d.line((x0,y,x1,y),fill=c,width=9); [d.line((x,y-26,x,y+26),fill=c,width=9) for x in(x0,x1)]; q=d.textbbox(((x0+x1)/2,y-52),t,font=f(44),anchor='mm'); d.rounded_rectangle((q[0]-12,q[1]-8,q[2]+12,q[3]+10),10,fill='white',outline=c,width=4); d.text(((x0+x1)/2,y-52),t,font=f(44),fill='black',anchor='mm')
A,d=card(170+140+540,'X','Too open. 10 rings are 4 cm long here,\nthe place in the neck and head is 1.3 cm','#D02020'); A.paste(Image.open('docs/owner_photos_local_spring_tape_flat_2026-12-30.png').convert('RGB'),(0,310)); dim(d,300,945,275,'10 rings now: 4 cm',RED); dim(d,1060,1280,275,'right: 1.3 cm',G)
B,d=card(560,'1','New spring from the same box. Cut both hooks\noff, then cut a piece of 10 tight rings'); spr(d,692,808,360,9,w=6); d.text((750,505),'10 rings, about half a cm long',font=f(42),fill='#444',anchor='mm')
C,d=card(560,'2','Pull it only to 5 cm and let go.\nMeasure. Then pull a little further each time'); spr(d,250,1250,360,9); L['arr'](d,[(230,360),(110,360)],20); L['arr'](d,[(1270,360),(1390,360)],20); d.text((750,505),'5 cm while you pull',font=f(42),fill='#444',anchor='mm')
E,d=card(560,'3','Stop when it stays 1.3 cm long by itself'); spr(d,600,900,290,9,h=170); dim(d,585,915,480,'1.3 cm',G)
o=Image.new('RGB',(1500,sum(i.height+20 for i in(A,B,C,E))),'white'); y=0
for i in(A,B,C,E): o.paste(i,(0,y)); y+=i.height+20
o.save('projects/couple_remote_bag/renders/Spring-length.jpg',quality=90); o.resize((900,int(o.height*.6))).save(sys.argv[1]); print(o.size)
