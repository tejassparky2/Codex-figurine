"""Second sheet for the customer (29 Dec 17:42: "remove the full stop", "remove change number 1 (short hair)"): approved picture | wobble version with long hair | how long hair can wobble -> renders/Wobble-long-hair.jpg"""
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
J='projects/couple_remote_bag/'; SS=2; W,H=2000,2330; S=Image.new('RGB',(W*SS,H*SS),(255,255,255)); D=ImageDraw.Draw(S,'RGBA')
R=lambda s,b=True:ImageFont.truetype('C:/Windows/Fonts/'+('segoeuib.ttf' if b else 'segoeui.ttf'),int(s*SS)); INK=(28,28,32); GR=(24,140,70); GY=(100,100,108); DK=(70,74,82)
def T(x,y,t,s,c=INK,b=True,a='la'): D.text((x*SS,y*SS),t,font=R(s,b),fill=c,anchor=a)
def pic(p,x,y,w):
    im=cv2.imread(J+'art/'+p); h=round(im.shape[0]*w/im.shape[1]); im=cv2.resize(im,(w*SS,h*SS),interpolation=3); S.paste(Image.fromarray(im[...,::-1]),(x*SS,y*SS)); return h
T(W/2,34,'Long hair stays, and both heads still wobble',58,INK,True,'ma'); PW=920; X1,X2,Y0=40,1040,196; k=PW/1024
T(X1+PW/2,126,'Your picture',44,GY,True,'ma'); T(X2+PW/2,126,'New wobble-head version',44,GR,True,'ma'); h=pic('front_1024.png',X1,Y0,PW); pic('long_apart.png',X2,Y0,PW); D.line([(W/2*SS,126*SS),(W/2*SS,(Y0+h)*SS)],fill=(215,215,220),width=2*SS)
Y=Y0+h+24; D.rounded_rectangle([40*SS,Y*SS,(W-40)*SS,(H-36)*SS],30*SS,fill=(245,245,247)); T(80,Y+22,'How her long hair works',40)
# her, taken apart: head with the upper hair lifted, lower hair stays on her back
z=np.load(J+'art/long_layers.npz'); cl=lambda k:z[k].astype('f4')
def layer(parts):      # [(mask, colour)] back to front -> RGBA
    A_=np.zeros((1535,1024),'f4'); C_=np.zeros((1535,1024,3),'f4')
    for m,co in parts: m=m[...,None]; C_=C_*(1-m)+co*m; A_=A_*(1-m[...,0])+m[...,0]
    C_=C_/np.maximum(A_,1e-3)[...,None]; return Image.fromarray(np.dstack([C_[...,::-1].clip(0,255),A_*255]).astype('u1'))
def put(im,box,x,y,Z,ang=0,piv=None):
    im=im.crop(tuple(int(v) for v in box))
    if ang: im=im.rotate(ang,center=(piv[0]-box[0],piv[1]-box[1]),resample=Image.BICUBIC)
    im=im.resize((round(im.width*Z*SS),round(im.height*Z*SS)),Image.LANCZOS); S.paste(im,(round(x*SS),round(y*SS)),im)
bodyL=layer([(cl('neck')*(np.arange(1535)[:,None]>655),cl('neckc')),(cl('nohair'),cl('col'))]); headL=layer([(cl('full'),cl('fullc')),(cl('head'),cl('col'))])
Z=.80; BX=(50,300,560,985); ox,oy=74,Y+104; LIFT=96; P=lambda x,y,l=0:(ox+(x-BX[0])*Z,oy+(y-BX[1]+LIFT-30-l)*Z)
hb=(120,290,575,900); b0=P(BX[0],560); n0=P(343,664); rx=17
h0=P(hb[0],hb[1],LIFT); put(headL,hb,h0[0],h0[1],Z,0,(343,650)); put(bodyL,(BX[0],560,BX[2],925),b0[0],b0[1],Z); D=ImageDraw.Draw(S,'RGBA')
D.ellipse([(n0[0]-rx)*SS,(n0[1]-6)*SS,(n0[0]+rx)*SS,(n0[1]+7)*SS],fill=(110,60,30))
for i in range(8):
    y=n0[1]-3-i*9.4; D.arc([(n0[0]-rx)*SS,(y-8)*SS,(n0[0]+rx)*SS,(y+8)*SS],0,180,fill=(190,196,205),width=int(5*SS)); D.arc([(n0[0]-rx)*SS,(y-13)*SS,(n0[0]+rx)*SS,(y+3)*SS],180,360,fill=(120,126,135),width=int(3.4*SS))
def lab(px,py,ty,t1,t2,col,lx=590):
    D.line([(px*SS,py*SS),((lx-8)*SS,ty*SS)],fill=col,width=4*SS); D.ellipse([(px-7)*SS,(py-7)*SS,(px+7)*SS,(py+7)*SS],fill=col); T(lx,ty-20,t1,33,col,True,'lm'); T(lx,ty+18,t2,29,GY,False,'lm')
p=P(470,560,LIFT); lab(*p,p[1]-40,'All her hair','moves with the head',GR); p=(n0[0]+rx,n0[1]-34); lab(*p,n0[1]-34,'Hidden spring','holds the head',DK); p=P(505,800,LIFT); lab(*p,p[1]+44,'Hair hangs free','about 4 mm behind her back',(190,70,20))
x=1010; T(x,Y+22,'What we changed after your message',38)
for i,(a,b,e) in enumerate((('Long hair is back','Same length as in your picture.','It is one piece with the head and moves with it.'),('Full stop removed','The words on the base are the same.',''),('Free space for the hair','There is a small gap between her hair and her back,','so the head can swing.'))):
    y=Y+(108,258,372)[i]; D.ellipse([(x)*SS,(y+4)*SS,(x+54)*SS,(y+58)*SS],fill=GR); T(x+27,y+30,str(i+1),32,(255,255,255),True,'mm'); T(x+76,y,a,36); T(x+76,y+44,b,31,GY,False); T(x+76,y+82,e,31,GY,False)
T(x,Y+556,'Same faces, same clothes.',34,INK); print('Y',Y)
S.resize((W,H),Image.LANCZOS).save(J+'renders/Wobble-long-hair.jpg',quality=93)
