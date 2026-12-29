"""pupils_sheet.py : approved picture | before | now, both persons' eyes at the same scale -> renders/Pupils-before-after.jpg"""
import sys; sys.path[:0]=['scripts']
import cv2, numpy as np, quick_render as Q, npz_store
from PIL import Image, ImageDraw, ImageFont
S='projects/couple_remote_bag/color_r1/'; A=cv2.cvtColor(cv2.imread('projects/couple_remote_bag/approved/couple_front.png'),cv2.COLOR_BGR2RGB); Q.shine(.35); pal='#E6BAA8,#0E0E10,#FFFFFF,#01387B,#BB1D11'.split(','); T=[]
for p in ('keep_v1/Couple-coloured-v1.npz','work/e5.npz'):
    z=np.load(S+p); T.append(Q.Studio(z['v'].astype('f4'),z['f'].astype('i8'),z['l'].astype(int),pal,-1))
W,H=1000,560; o=Image.new('RGB',(3*W+40,2*H+90),'white'); d=ImageDraw.Draw(o); f=ImageFont.truetype('arialbd.ttf',44)
for k,t in enumerate(('Approved picture','Before (saved)','Now')): d.text((k*(W+20)+20,18),t,fill='black',font=f)
for r,((x0,x1,y0),bx) in enumerate((((400,798,1000),(-34.5,-13.5,91.3,102.5)),((1405,1803,660),(15.5,36.5,109.,120.)))):
    a=A[y0:y0+int((x1-x0)*H/W),x0:x1]; o.paste(Image.fromarray(cv2.resize(a,(W,H),interpolation=cv2.INTER_CUBIC)),(0,80+r*(H+10)))
    for k,s in enumerate(T): o.paste(s.shot(0,[bx[0],bx[1],-30,0,bx[2],bx[3]],W,H,margin=.0),((k+1)*(W+20),80+r*(H+10)))
o.save('projects/couple_remote_bag/renders/Pupils-before-after.jpg',quality=93); print(o.size)
