"""sheets.py : renders/Car-final.jpg (6 sides) + Car-close-ups.jpg from real_pics.py's shots"""
import cv2,numpy as np; from PIL import Image,ImageDraw,ImageFont
J='projects/man_on_white_suv/'; W=J+'car/w/fi_'; f=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',38)
def crop(n,w,h,pad=30):
    i=cv2.imread(W+n+'.png'); m=(i.min(2)<205)|((i.max(2).astype(int)-i.min(2))>14); ys,xs=np.where(m); y0,y1,x0,x1=max(ys.min()-pad,0),min(ys.max()+pad,i.shape[0]),max(xs.min()-pad,0),min(xs.max()+pad,i.shape[1]); q=i[y0:y1,x0:x1]; s=min(w/q.shape[1],h/q.shape[0]); r=cv2.resize(q,None,fx=s,fy=s,interpolation=cv2.INTER_AREA); o=np.full((h,w,3),255,np.uint8); a=(h-r.shape[0])//2; b=(w-r.shape[1])//2; o[a:a+r.shape[0],b:b+r.shape[1]]=r; return o
rows=[[('front','Front'),('q','Corner')],[('left','Left side'),('right','Right side')],[('back','Back'),('bq','Back corner')]]; S=Image.new('RGB',(2200,3000),'white'); d=ImageDraw.Draw(S)
for r,row in enumerate(rows):
    h=[1010,760,860][r]; y=[10,1080,1900][r]
    for c,(n,t) in enumerate(row): S.paste(Image.fromarray(crop(n,1080,h)[:,:,::-1]),(c*1100+10,y)); d.text((c*1100+550,y+h+28),t,font=f,fill=(90,90,90),anchor='mm')
S.crop((0,0,2200,2820)).save(J+'renders/Car-final.jpg',quality=93)
S=Image.new('RGB',(2020,1640),'white'); d=ImageDraw.Draw(S)
for k,(n,t) in enumerate([('side','Side window and mirror'),('top','Windscreen, roof rail, wheel arch'),('rear','Tail lights, bar, badge, bumper'),('bon','Man on the bonnet')]): i=Image.open(W+n+'.png').convert('RGB').resize((1000,733),Image.LANCZOS); S.paste(i,((k%2)*1020,(k//2)*820)); d.text(((k%2)*1020+500,(k//2)*820+772),t,font=f,fill=(60,60,60),anchor='mm')
S.save(J+'renders/Car-close-ups.jpg',quality=93)
