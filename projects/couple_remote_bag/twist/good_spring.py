"""good_spring.py : owner 30 Dec ~18:10, spring on the tape: 9 middle rings 1.53 mm apart over 12.2 mm = right; the two end rings stand off (left 3.9 mm away but flat, right slanted) -> swing + renders/Good-spring.jpg"""
import sys; OUT=sys.argv[1]; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; import runpy; from PIL import Image,ImageDraw
sys.argv=['x',OUT]; O=runpy.run_path('projects/couple_remote_bag/twist/expand_steps.py',run_name='x'); card,tag,arr,f,G,RED=[O[k] for k in('card','tag','arr','f','G','RED')]; W=1200
i=Image.open('docs/owner_photos_local_spring_good_flat_2026-12-30.png').convert('RGB').crop((80,440,1480,1060)); H=int(620*W/1400); i=i.resize((W,H),Image.LANCZOS); T=lambda x,y:((x-80)*W/1400,(y-440)*W/1400+170+90)
A,d=card(170+90+H+110,'1','The middle is perfect: 9 rings, 1.2 cm.\nOnly the 2 end rings are wrong'); A.paste(i,(0,260)); x0,x1=T(437,0)[0],T(1133,0)[0]; d.line((x0,232,x1,232),fill=G,width=9); [d.line((x,212,x,252),fill=G,width=9) for x in(x0,x1)]; tag(d,(x0+x1)/2,205,'1.2 cm: right',G,34)
for a,b,c,e in((160,555,330,960),(1160,560,1345,1050)): d.ellipse((*T(a,b),*T(c,e)),outline=RED,width=9)
tag(d,150,260+H+52,'too far away',RED,36); tag(d,1010,260+H+52,'slanted',RED,36)
def ell(d,x,y,l=0,w=10,c='#2B2F34',rx=17,ry=95): 
    k=Image.new('RGBA',(400,400)); q=ImageDraw.Draw(k); q.ellipse((200-rx,200-ry,200+rx,200+ry),outline=c,width=w); return k.rotate(l,resample=Image.BICUBIC)
B,d=card(690,'2','With pliers press both end rings flat\nagainst the next ring'); 
for y,offs,ls,cc in((330,(-105,75),(0,-28),RED),(560,(-24,24),(0,0),G)):
    for j in range(9): k=ell(d,0,0); B.paste(k,(int(380+j*42-200),y-200),k)
    for o0,l0,x in zip(offs,ls,(380,380+8*42)): k=ell(d,0,0,l0,12,cc); B.paste(k,(int(x+o0-200),y-200),k)
d=ImageDraw.Draw(B); arr(d,(150,330),(215,330),16); arr(d,(930,330),(865,330),16); d.text((985,330),'now',font=f(44),fill=RED,anchor='lm'); d.text((985,560),'right',font=f(44),fill=G,anchor='lm')
C,d=card(430,'3','Check: it stands straight on the table\nand is about 1.3 cm high'); 
for j in range(10): y=395-j*17; d.line((500,y+6,700,y-6),fill='#2B2F34',width=9)
d.rectangle((380,403,820,420),fill='#B9BDC4'); d.line((750,236,750,402),fill=G,width=8); d.text((770,320),'1.3 cm',font=f(44),fill=G,anchor='lm')
Z=Image.new('RGB',(W,A.height+B.height+C.height+40),'white'); y=0
for q in(A,B,C): Z.paste(q,(0,y)); y+=q.height+20
Z.save('projects/couple_remote_bag/renders/Good-spring.jpg',quality=90); Z.resize((780,int(Z.height*.65))).save(OUT)
import sim3d as S,twist as t
for n in('HIM','HER'):
    for N,L,w in((9,.0135,'both end rings pressed flat'),(7,.0115,'both end rings cut off')): h=S.Head(n,.46e-3,N,L,7.55e-3,S.SE,.038,True).tap(S.P0,S.DR); q=S.stats(h); print(n,w,f"{q['per_s']:.1f} a second, {q['top_mm']:.0f} mm, {q['end_n']:.0f} swings")
