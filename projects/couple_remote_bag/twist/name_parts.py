"""name_parts.py PHOTO OUT : names every part of kit v8 on the owner's own photo (31 Dec, 01:25)."""
import sys; from PIL import Image,ImageDraw,ImageFont
a=Image.open(sys.argv[1]).convert('RGB').crop((60,400,1160,1290)); k=1.5; a=a.resize((int(a.width*k),int(a.height*k)),Image.LANCZOS)
W=Image.new('RGB',(a.width,a.height+330),'white'); W.paste(a,(0,110)); d=ImageDraw.Draw(W); f=lambda s,b=True:ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if b else 'C:/Windows/Fonts/arial.ttf',s)
P=lambda x,y:((x-60)*k,(y-400)*k+110); HER,HIM,SP=(214,24,60),(20,90,210),(90,90,90)
d.text((20,28),'START WITH HER: use parts 1, 2, 3',font=f(50),fill=HER)
def lab(x,y,r,tx,ty,t,c,num=None,w=7):
    X,Y=P(x,y); R=r*k; d.ellipse((X-R,Y-R,X+R,Y+R),outline=c,width=w); f1=f(34); b=d.textbbox((0,0),t,font=f1); TX,TY=P(tx,ty); bw,bh=b[2]+24+(56 if num else 0),50
    cx,cy=min(max(X,TX),TX+bw),min(max(Y,TY),TY+bh); L=((cx-X)**2+(cy-Y)**2)**.5
    if L>R: d.line((X+(cx-X)*R/L,Y+(cy-Y)*R/L,cx,cy),fill=c,width=6)
    d.rounded_rectangle((TX,TY,TX+bw,TY+bh),10,fill=c)
    if num: d.ellipse((TX+6,TY+5,TX+46,TY+45),fill='white'); d.text((TX+16,TY+5),str(num),font=f(34),fill=c)
    d.text((TX+12+(48 if num else 0),TY+5),t,font=f1,fill='white')
lab(882,890,62,850,985,'HER neck',HER,1); lab(352,940,64,250,1195,'HER head pin',HER,2); lab(952,572,98,700,415,'HER spring',HER,3)
lab(465,868,68,395,735,'HER neck, spare',SP); lab(548,1072,62,640,1080,'HER head pin, spare',SP)
lab(235,840,60,75,735,'HIS neck',HIM); lab(247,945,62,70,1050,'HIS head',HIM); lab(567,926,60,600,1010,'HIS, spare',SP); lab(640,942,52,700,935,'HIS, spare',SP); lab(850,645,58,560,640,'HIS spring: pull',HIM); lab(618,812,46,655,765,'round plate, spare',SP)
y=a.height+125
for i,(t,c) in enumerate((('HIS head pin has a small DOT in the middle. HERS has no dot.',(0,0,0)),('HER spring: press it till it drops flat into the window. Bend the loose wire end in.',HER),('HIS spring is too short: pull it slowly till it just fills the window (15.5 mm).',HIM),('No glue yet.',(0,0,0)))): d.text((20,y+48*i),t,font=f(36),fill=c)
W.save(sys.argv[2],quality=90); print(W.size)
