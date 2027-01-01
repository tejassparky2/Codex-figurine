"""pic_1pm.py : the four steps at 1 pm (one Light Beige spool for two printers) as one picture -> renders/Golf-1pm-steps.png"""
from PIL import Image,ImageDraw,ImageFont
F=lambda s,b=True:ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if b else 'C:/Windows/Fonts/arial.ttf',s); I=Image.new('RGB',(1500,2250),'white'); d=ImageDraw.Draw(I)
C=dict(Blue=('#01387B','Royal Blue'),Beige=('#D7CAAB','Light Beige'),White=('#FFFFFF','Pure White'),Black=('#0E0E10','Black'),Silver=('#8C979D','Simply Silver'),Apricot=('#E6BAA8','Apricot'),Rust=('#8D4931','Rust Copper'))
RED,GRN='#C8102E','#118A2E'
def spool(x,y,c,r=46): d.ellipse((x-r,y-r,x+r,y+r),fill=C[c][0],outline='black',width=3); d.ellipse((x-13,y-13,x+13,y+13),fill='white',outline='black',width=3)
def arrow(x0,y0,x1,y1,col):
    d.line((x0,y0,x1,y1),fill=col,width=12); s=1 if y1>y0 else -1
    if abs(x1-x0)>abs(y1-y0): s=1 if x1>x0 else -1; d.polygon([(x1+s*26,y1),(x1-s*8,y1-26),(x1-s*8,y1+26)],fill=col)
    else: d.polygon([(x1,y1+s*26),(x1-26,y1-s*8),(x1+26,y1-s*8)],fill=col)
def mid(x,y,t,f,col='black'): w=d.textlength(t,font=f); d.text((x-w/2,y),t,font=f,fill=col)
def panel(y,h,n,prn,title):
    d.rounded_rectangle((30,y,1470,y+h),24,outline='black',width=4); d.ellipse((55,y+22,135,y+102),fill='black'); mid(95,y+32,str(n),F(52),'white'); d.rounded_rectangle((160,y+26,290,y+98),14,fill='#333333' if prn=='U1' else '#0B7A3B'); mid(225,y+34,prn,F(50),'white'); d.text((320,y+36),title,font=F(44),fill='black')
def place(x,y,n): d.rounded_rectangle((x-120,y,x+120,y+66),12,outline='black',width=4); mid(x,y+8,'place %d'%n,F(40))
X=[215,570,925,1280]
mid(750,28,'1 pm: one Light Beige spool, two printers',F(58))
y=120; panel(y,470,1,'U1','take all four OUT')
for x,n,c in zip(X,(1,2,3,4),('Blue','Beige','White','Black')): place(x,y+370,n); arrow(x,y+350,x,y+290,RED); spool(x,y+205,c); d.text((x+54,y+182),C[c][1].split()[0],font=F(34),fill='black') if 0 else mid(x,y+118,C[c][1],F(34))
y=620; panel(y,470,2,'A1','Light Beige IN, then press Resume')
for x,n,c in zip(X,(1,2,3,4),(None,'Beige','Rust',None)):
    place(x,y+370,n)
    if c=='Beige': mid(x,y+118,C[c][1],F(34)); spool(x,y+205,c); arrow(x,y+268,x,y+330,GRN); mid(x+75,y+275,'IN',F(40),GRN)
    elif c: mid(x,y+118,C[c][1],F(34)); spool(x,y+205,c); arrow(x,y+350,x,y+290,RED); mid(x+90,y+300,'OUT',F(40),RED)
    else: mid(x,y+290,'stays',F(38),'#666666')
y=1120; panel(y,470,3,'U1','put these IN, do NOT press Resume yet')
for x,n,c in zip(X,(1,2,3,4),('Silver',None,'Apricot','Rust')):
    place(x,y+370,n)
    if c: mid(x,y+118,C[c][1],F(34)); spool(x,y+205,c); arrow(x,y+268,x,y+330,GRN)
    else: mid(x,y+290,'still empty',F(38),'#666666')
y=1620; panel(y,590,4,'U1','about 40 minutes later: Light Beige back')
d.rounded_rectangle((120,y+250,470,y+400),18,outline='#0B7A3B',width=6); mid(295,y+262,'A1',F(50),'#0B7A3B'); mid(295,y+325,'place 2',F(44)); spool(750,y+325,'Beige',62); mid(750,y+205,'Light Beige',F(38)); arrow(490,y+325,650,y+325,GRN); arrow(840,y+325,990,y+325,GRN); d.rounded_rectangle((1040,y+250,1390,y+400),18,outline='#333333',width=6); mid(1215,y+262,'U1',F(50),'#333333'); mid(1215,y+325,'place 2',F(44)); d.rounded_rectangle((430,y+455,1070,y+545),18,fill=GRN); mid(750,y+472,'now press Resume on the U1',F(44),'white')
I.save('projects/golf_manager_200/renders/Golf-1pm-steps.png')
