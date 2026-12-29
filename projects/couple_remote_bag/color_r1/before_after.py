"""before_after.py : saved version 1 beside the new one: whole couple, and both faces big -> renders/Before-after-*.jpg"""
import sys; sys.path[:0]=['scripts']
import numpy as np, quick_render as Q, npz_store
from PIL import Image, ImageDraw, ImageFont
S='projects/couple_remote_bag/color_r1/'; O='projects/couple_remote_bag/renders/'; Q.shine(.35); Q.whiten(); pal='#E6BAA8,#0E0E10,#FFFFFF,#01387B,#BB1D11'.split(','); T=[]
for p in ('keep_v1/Couple-coloured-v1.npz','work/e5.npz'):
    z=np.load(S+p); T.append(Q.Studio(z['v'].astype('f4'),z['f'].astype('i8'),z['l'].astype(int),pal,-1))
f=ImageFont.truetype('arialbd.ttf',56); W,H=1000,1000; o=Image.new('RGB',(2*W+20,2*H+100),'white'); d=ImageDraw.Draw(o)
for k,t in enumerate(('BEFORE','AFTER')):
    d.text((k*(W+20)+W//2-120,18),t,fill='black',font=f)
    for r,b in enumerate(([-37.5,-7.5,-40,40,77,107],[13.5,43.5,-40,40,96,126])): o.paste(T[k].shot(0,b,W,H,margin=0),(k*(W+20),90+r*(H+10)))
o.save(O+'Before-after-faces.jpg',quality=93); W,H=1100,1500; o=Image.new('RGB',(2*W+20,H+90),'white'); d=ImageDraw.Draw(o)
for k,t in enumerate(('BEFORE','AFTER')): d.text((k*(W+20)+W//2-120,18),t,fill='black',font=f); o.paste(T[k].shot(0,None,W,H,margin=.02),(k*(W+20),90))
o.save(O+'Before-after-couple.jpg',quality=93)
