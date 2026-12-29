"""Sheet for the customer: the approved picture, the wobble-head version, and a small drawing of how it works -> renders/Wobble-head-why.jpg"""
import cv2, numpy as np, os
from PIL import Image, ImageDraw, ImageFont
J='projects/couple_remote_bag/'; os.makedirs(J+'renders',exist_ok=True)
SS=2; W,H=2000,2200; S=Image.new('RGB',(W*SS,H*SS),(255,255,255)); D=ImageDraw.Draw(S,'RGBA')
R=lambda s,b=True:ImageFont.truetype('C:/Windows/Fonts/'+('segoeuib.ttf' if b else 'segoeui.ttf'),int(s*SS))
INK=(28,28,32); OR=(232,92,20); GR=(24,140,70); GY=(110,110,118)
def T(x,y,t,s,c=INK,b=True,a='la'): D.text((x*SS,y*SS),t,font=R(s,b),fill=c,anchor=a)
def pic(p,x,y,w):
    im=cv2.imread(J+'art/'+p); h=round(im.shape[0]*w/im.shape[1]); im=cv2.resize(im,(w*SS,h*SS),interpolation=3); S.paste(Image.fromarray(im[...,::-1]),(x*SS,y*SS)); return h
def num(x,y,n,c,r=27): D.ellipse([(x-r)*SS,(y-r)*SS,(x+r)*SS,(y+r)*SS],fill=c,outline=(255,255,255),width=4*SS); T(x,y-1,str(n),32,(255,255,255),True,'mm')
def ring(x,y,rx,ry,c,w=7): D.ellipse([(x-rx)*SS,(y-ry)*SS,(x+rx)*SS,(y+ry)*SS],outline=c,width=w*SS)
def curve(P,c,w=8,ends=True,L=20):
    P=np.array(P,float); t=np.linspace(0,1,60)[:,None]; q=(1-t)**2*P[0]+2*t*(1-t)*P[1]+t*t*P[2]; q*=SS
    D.line([tuple(v) for v in q],fill=c,width=w*SS,joint='curve')
    for e,d in ((q[-1],q[-1]-q[-6]),(q[0],q[0]-q[5])) if ends else ():
        d/=np.hypot(*d); n=np.array([-d[1],d[0]]); D.polygon([tuple(e+d*L*SS),tuple(e+n*L*.75*SS),tuple(e-n*L*.75*SS)],fill=c)
T(W/2,34,'Small changes so both heads can really wobble',58,INK,True,'ma')
PW=920; X1,X2,Y0=40,1040,200; k=PW/1024
T(X1+PW/2,128,'Your picture',44,OR,True,'ma'); T(X2+PW/2,128,'Wobble-head version',44,GR,True,'ma')
h=pic('front_1024.png',X1,Y0,PW); pic('wobble_apart.png',X2,Y0,PW); D.line([(W/2*SS,130*SS),(W/2*SS,(Y0+h)*SS)],fill=(215,215,220),width=2*SS)
p=lambda X,x,y:(X+x*k,Y0+y*k)
# before: where a head would hit something
for (x,y,rx,ry,n,nx,ny) in ((500,740,56,112,1,590,810),(205,640,60,62,2,92,570),(592,425,40,80,3,560,315),(481,520,34,92,4,440,300)):
    a=p(X1,x,y); ring(*a,rx*k,ry*k,OR); num(*p(X1,nx,ny),n,OR)
# after: free space
DL=51-24; R2=24      # she moved 27 px left, he 24 px right in this picture
for (x,y,rx,ry,n,nx,ny) in ((405,668,56,28,1,497,678),(129,635,36,52,2,73,560),(588+R2,425,40,80,3,520+R2,350),(456,505,34,84,4,462,611)):
    a=p(X2,x,y); ring(*a,rx*k,ry*k,GR); num(*p(X2,nx,ny),n,GR)
curve([p(X2,200-DL,330),p(X2,320-DL,235),p(X2,425-DL,325)],GR); curve([p(X2,620+R2,165),p(X2,735+R2,85),p(X2,850+R2,165)],GR)
# how it works
Y=Y0+h+30; D.rounded_rectangle([40*SS,Y*SS,(W-40)*SS,(H-40)*SS],30*SS,fill=(245,245,247))
# the real picture taken apart: his head lifted off, the spring between head and neck
c=cv2.imread(J+'art/wobble_cut.png',-1); c=cv2.resize(c,(2048,3070),interpolation=3)[...,[2,1,0,3]]; q=2      # 2 px per picture px
yy,xx=np.mgrid[:3070,:2048]; man=(cv2.connectedComponents((c[...,3]>100).astype('u1'))[1]); man=man==man[1400,1400]; man=cv2.dilate(man.astype('u1'),np.ones((5,5),'u1'))>0
lum=c[...,:3].max(2); hm=man&(yy<516*q)&(xx>583*q); hm&=~((yy>498*q)&(xx>640*q)&(xx<765*q)&(lum>95)); hm|=man&(xx>745*q)&(yy<535*q)&(lum<=95)
bm=man&~cv2.dilate(hm.astype('u1'),np.ones((7,7),'u1')).astype(bool)&~((yy<513*q)&(xx>583*q))
def layer(m,box):
    e=c.copy(); e[...,3]=np.where(m,e[...,3],0); x0,y0,x1,y1=[v*q for v in box]; return Image.fromarray(e[y0:y1,x0:x1])
Z=.60; BX=(330,0,930,711); ox,oy=62,Y+66; LIFT=86
def put(im,x,y,scale): im=im.resize((round(im.width*scale),round(im.height*scale)),Image.LANCZOS); S.paste(im,(round(x*SS),round(y*SS)),im)
put(layer(bm,BX),ox,oy+(LIFT-40)*Z,Z*SS/q)
P2=lambda x,y,l=0:((ox+(x-BX[0])*Z),(oy+(y+LIFT-40-l)*Z)); D=ImageDraw.Draw(S,'RGBA')
n0=P2(701,513); D.ellipse([(n0[0]-15)*SS,(n0[1]-5)*SS,(n0[0]+15)*SS,(n0[1]+6)*SS],fill=(110,60,30))
for i in range(9):      # coils
    y=n0[1]-3-i*7.6; D.arc([(n0[0]-15)*SS,(y-7)*SS,(n0[0]+15)*SS,(y+7)*SS],0,180,fill=(70,76,86),width=int(4.4*SS)); D.arc([(n0[0]-15)*SS,(y-10.8)*SS,(n0[0]+15)*SS,(y+3.2)*SS],180,360,fill=(165,171,180),width=int(3*SS))
hb=(543,120,930,560); hd=layer(hm,hb); hd=hd.rotate(-7,center=((701-hb[0])*q,(505-hb[1])*q),resample=Image.BICUBIC,expand=False); h0=P2(hb[0],hb[1],LIFT); put(hd,h0[0],h0[1],Z*SS/q); D=ImageDraw.Draw(S,'RGBA')
lx=ox+(BX[2]-BX[0])*Z+6; D.line([((n0[0]+20)*SS,(n0[1]-24)*SS),((lx+4)*SS,(n0[1]-24)*SS)],fill=(70,74,82),width=4*SS); T(lx+14,n0[1]-24,'spring, hidden',32,(70,74,82),True,'lm'); T(lx+14,n0[1]+14,'inside the head',32,(70,74,82),True,'lm')
T(80,Y+24,'How it works',40)
x=800; T(x,Y+24,'Each head is a separate piece on a hidden spring.',38); T(x,Y+76,'If anything touches the head, it stops moving. So we changed only:',34,GY,False)
for i,(a,b) in enumerate((('Her hair ends above the shoulders','Long hair would rest on her back and hold the head still.'),('Her phone is a little further out','So it never hits her hair when the head moves.'),('His raised arm leans further out','So his head does not knock against the arm.'),('They stand a little further apart','So her head does not hit his arm. The base is 6 mm wider.'))):
    y=Y+140+i*86; num(x+27,y+34,i+1,GR); T(x+76,y,a,36); T(x+76,y+44,b,31,GY,False)
T(x,Y+486,'Same faces, same clothes, same words on the base.',34,INK)
S.resize((W,H),Image.LANCZOS).save(J+'renders/Wobble-head-why.jpg',quality=93); print('Y',Y,'H',H)
