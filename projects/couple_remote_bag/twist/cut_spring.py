"""cut_spring.py : owner 30 Dec "New" (fresh spring, hooks off, bent in the middle) -> renders/Cut-spring.jpg: two cuts, two springs (rings counted in his photo: 11 tight | 4-5 open | 11 tight)"""
import sys; OUT=sys.argv[1]; sys.path[:0]=['projects/couple_remote_bag/twist']; import runpy; from PIL import Image,ImageDraw,ImageOps
sys.argv=['x',OUT]; O=runpy.run_path('projects/couple_remote_bag/twist/open_steps.py',run_name='x'); card,spr,dim,f,L,G,RED=[O[k] for k in('card','spr','dim','f','L','G','RED')]
i=ImageOps.exif_transpose(Image.open('docs/owner_photos_local_spring_new_2026-12-30.jpg')).convert('RGB'); k=i.width/1500; c=i.crop([int(v*k) for v in(370,1220,730,1420)]).resize((1500,833),Image.LANCZOS); q=1500/1800
A,d=card(170+833+130,'1','Make two cuts at the red lines.\nThat gives you 2 good springs'); A.paste(c,(0,170)); T=lambda x,y:(x*q,y*q+170)
for a,b in(((1078,190),(968,790)),((648,95),(668,735))): d.line((*T(*a),*T(*b)),fill=RED,width=11)
def lab(x,y,t,cc): b=d.multiline_textbbox((x,y),t,font=f(42),anchor='mm',align='center'); d.rounded_rectangle((b[0]-12,b[1]-8,b[2]+12,b[3]+12),10,fill='white',outline=cc,width=5); d.multiline_text((x,y),t,font=f(42),fill='black',anchor='mm',align='center')
lab(300,1050,'spring 2\nabout 11 rings',G); lab(735,1050,'middle: bent,\nthrow away',RED); lab(1180,1050,'spring 1\n11 rings',G)
C,d=card(560,'2','Pull each one to 5 cm and let go.\nMeasure. Then a little further each time'); spr(d,250,1250,360,10); L['arr'](d,[(230,360),(110,360)],20); L['arr'](d,[(1270,360),(1390,360)],20); d.text((750,505),'pull straight, do not bend it',font=f(42),fill='#444',anchor='mm')
E,d=card(560,'3','Stop when it stays 1.3 cm long by itself'); spr(d,600,900,290,10,h=170); dim(d,585,915,480,'1.3 cm',G)
o=Image.new('RGB',(1500,sum(x.height+20 for x in(A,C,E))),'white'); y=0
for x in(A,C,E): o.paste(x,(0,y)); y+=x.height+20
o.save('projects/couple_remote_bag/renders/Cut-spring.jpg',quality=90); o.resize((900,int(o.height*.6))).save(OUT); print(o.size)
