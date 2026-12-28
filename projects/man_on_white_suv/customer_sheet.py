"""customer_sheet.py : the pictures for the customer: plain white, all sides -> renders/Customer-3D-model.jpg (one sheet) + Customer-1-front / -2-corner / -3-face.jpg."""
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
J='projects/man_on_white_suv/'; W=J+'car/w/cu_'
def crop(n,pad=40):
    i=cv2.imread(W+n+'.png'); m=(i.min(2)<225); ys,xs=np.where(m); y0,y1,x0,x1=max(ys.min()-pad,0),min(ys.max()+pad,i.shape[0]),max(xs.min()-pad,0),min(xs.max()+pad,i.shape[1]); q=i[y0:y1,x0:x1].astype(np.float32); h,w=q.shape[:2]; X,Y=np.minimum(np.arange(w),np.arange(w)[::-1]),np.minimum(np.arange(h),np.arange(h)[::-1]); e=np.clip(np.minimum(X[None,:],Y[:,None])/(pad*1.6),0,1); e=(e*e*(3-2*e))[...,None]; fig=cv2.GaussianBlur(cv2.dilate((cv2.morphologyEx(((q.max(2)-q.min(2)>14)|(q.max(2)<120)).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((9,9)))),np.ones((5,5))).astype(np.float32),(0,0),2)[...,None]; a=np.maximum(e,fig); return np.clip(255+(q-255)*a,0,255).astype(np.uint8)      # the floor shadow fades to white at the rim
def fit(i,w,h): s=min(w/i.shape[1],h/i.shape[0]); r=cv2.resize(i,None,fx=s,fy=s,interpolation=cv2.INTER_AREA); o=np.full((h,w,3),255,np.uint8); y,x=h-r.shape[0],(w-r.shape[1])//2; o[y:y+r.shape[0],x:x+r.shape[1]]=r; return o
top=np.hstack([fit(crop('front'),900,1020),fit(crop('q'),1300,1020)]); mid=np.hstack([fit(crop('left'),1100,640),fit(crop('right'),1100,640)]); bot=np.hstack([fit(crop('back'),900,900),fit(crop('bq'),1300,900)])
gap=np.full((70,2200,3),255,np.uint8); S=np.vstack([gap,top,gap,mid,gap,bot,gap]); im=Image.fromarray(S[:,:,::-1]); d=ImageDraw.Draw(im); F=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',34)
y1=70+1020+36; y2=y1+640+70; y3=y2+900+70
for x,y,t in ((450,y1,'Front'),(1550,y1,'Corner'),(550,y2,'Left side'),(1650,y2,'Right side'),(450,y3,'Back'),(1550,y3,'Back corner')): d.text((x,y),t,font=F,fill=(90,90,90),anchor='mm')
im.save(J+'renders/Customer-3D-model.jpg',quality=93); print(im.size)
cv2.imwrite(J+'renders/Customer-1-front.jpg',crop('front'),[1,94]); cv2.imwrite(J+'renders/Customer-2-corner.jpg',crop('q'),[1,94])
