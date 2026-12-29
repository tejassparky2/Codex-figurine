"""Approved Tripo input (light grey) + the sheet for the owner: front, back, where the two heads would be cut for wobble."""
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
J='projects/couple_remote_bag/'
c=cv2.imread(J+'art/front_cut.png',-1); a=c[...,3:]/255.; f=(c[...,:3]*a+214*(1-a)).astype('u1'); b=cv2.imread(J+'art/back_x4.png')
cv2.imwrite(J+'approved/couple_front.png',f); cv2.imwrite(J+'approved/couple_back.png',b)
H=1100; g=lambda x:Image.fromarray(cv2.resize(x[:2990],(round(x.shape[1]*H/2990),H),interpolation=3)[...,::-1])
F,B=g(f),g(b); W=g(f); k=H/2990*2268/683; d=ImageDraw.Draw(W,'RGBA'); ft=lambda s:ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',s)
def dash(p,q,col,w=6):
    p,q=np.array(p,float)*k,np.array(q,float)*k; n=max(2,int(np.hypot(*(q-p))/16))
    for i in range(0,n,2): d.line([tuple(p+(q-p)*i/n),tuple(p+(q-p)*min(i+1,n)/n)],fill=col,width=w)
G=(0,150,60,255); O=(255,120,0,255)
dash((425,345),(515,345),G); dash((205,441),(272,441),G)
for pts in ([(150,440),(178,470),(166,560),(158,562)],[(300,440),(330,470),(352,545),(345,560)]): d.line([tuple(np.array(p)*k) for p in pts],fill=O,width=7)
d.line([tuple(np.array(p)*k) for p in ((380,283),(393,283))],fill=O,width=9); d.ellipse([370*k,268*k,403*k,300*k],outline=O,width=5)
S=Image.new('RGB',(F.width*3+40,H+70),'white'); D=ImageDraw.Draw(S)
for i,(m,t) in enumerate(((F,'Front'),(B,'Back'),(W,'Wobble heads: green = cut, orange = needs a gap'))):
    x=i*(F.width+20); S.paste(m,(x,70)); D.text((x+14,16),t,font=ft(34 if i<2 else 27),fill=(30,30,30))
S.save(J+'art/Couple-front-back-wobble.jpg',quality=92); print(S.size,f.shape,b.shape)
