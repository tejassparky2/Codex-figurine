"""coin_steps.py -> renders/Coin-test.jpg : try the spring on the table with two 10 rupee coins (numbers: coin_test.py)"""
import sys; OUT=sys.argv[1]; import runpy; from PIL import Image,ImageDraw
sys.argv=['x',OUT]; O=runpy.run_path('projects/couple_remote_bag/twist/open_steps.py',run_name='x'); f,L,G,RED=[O[k] for k in('f','L','G','RED')]; arr=L['arr']
def card(h,n,t): o=Image.new('RGB',(1200,h),'white'); d=ImageDraw.Draw(o); d.ellipse((24,24,134,134),fill=G); d.text((79,79),n,font=f(74),fill='white',anchor='mm'); d.multiline_text((165,79),t,font=f(50),fill='black',anchor='lm',spacing=8); d.rectangle((0,0,1199,h-1),outline='#D0D4D8',width=3); return o,d
def spring(d,cx,y0,y1,n,lean=0,w=9): 
    for i in range(n+1): q=i/n; x=cx+lean*q*q; y=y0+(y1-y0)*q; d.ellipse((x-95,y-16,x+95,y+16),outline='#30343A',width=w)
A,d=card(620,'1','Open the 10-ring spring first,\nuntil it stays 1.3 cm'); spring(d,350,510,440,9,w=7); arr(d,[(520,470),(650,470)],20); spring(d,850,520,340,9); d.line((985,340,985,520),fill=G,width=9); [d.line((963,y,1007,y),fill=G,width=9) for y in(340,520)]; d.text((1020,430),'1.3 cm',font=f(44),fill='black',anchor='lm')
B,d=card(840,'2','Stick it upright on the table. Stick two\n10-rupee coins on top (double-side tape)'); d.rectangle((150,730,1050,760),fill='#B9BDC4'); d.rounded_rectangle((480,716,720,732),6,fill='#7DB8E8'); spring(d,600,700,520,9); d.rounded_rectangle((480,488,720,504),6,fill='#7DB8E8'); [d.rounded_rectangle((420,y,780,y+26),8,fill='#D8B04A',outline='#7A5C10',width=4) for y in(434,462)]; d.text((830,460),'2 coins = 15 g,\nabout his head',font=f(40),fill='black',anchor='lm'); d.text((760,722),'tape',font=f(40),fill='black',anchor='lm')
C,d=card(840,'3','Tap the coins softly from the side.\nCount the swings'); d.rectangle((150,730,1050,760),fill='#B9BDC4'); spring(d,600,710,520,9,60); [d.polygon([(484,y-26),(842,y+30),(838,y+56),(480,y)],fill='#D8B04A',outline='#7A5C10') for y in(432,460)]; arr(d,[(250,430),(400,430)],20); d.text((600,340),'about 3 in one second = like the video',font=f(46),fill=G,anchor='mm'); d.text((600,800),'10 in one second = too stiff',font=f(42),fill='#D02020',anchor='mm')
def tight(im,a,b): t=Image.new('RGB',(1200,im.height-(b-a)),'white'); t.paste(im.crop((0,0,1200,a)),(0,0)); t.paste(im.crop((0,b,1200,im.height)),(0,a)); return t
A,B,C=tight(A,160,290),tight(B,160,390),tight(C,160,290)
o=Image.new('RGB',(1200,A.height+B.height+C.height+40),'white'); y=0
for x in(A,B,C): o.paste(x,(0,y)); y+=x.height+20
o.save('projects/couple_remote_bag/renders/Coin-test.jpg',quality=90); o.resize((720,int(o.height*.6))).save(OUT)
