"""chin_pic.py : the one leak of the 25-angle check, before / after, and the couple from below -> renders/Leak-check-chin.jpg"""
import sys; sys.path[:0]=['scripts']
import numpy as np, quick_render as Q, npz_store
from PIL import Image, ImageDraw, ImageFont
W='projects/couple_remote_bag/color_r1/work/'; Q.whiten(); pal='#E6BAA8,#0E0E10,#FFFFFF,#01387B,#BB1D11'.split(','); f=ImageFont.truetype('arialbd.ttf',40); I=[]
for p,t in (('e6.npz','BEFORE: black patch under his chin'),('e8.npz','AFTER')):
    z=np.load(W+p); s=Q.Studio(z['v'].astype('f4'),z['f'].astype('i8'),z['l'].astype(int),pal,-1); I.append((t,s.shot(10,[13,41,-14,14,84,108],950,850,margin=-.05,elev=-42,fast=True)))
o=Image.new('RGB',(1920,920),'white'); d=ImageDraw.Draw(o)
for k,(t,i) in enumerate(I): o.paste(i,(k*970,70)); d.text((k*970+20,14),t,fill='black',font=f)
o.save('projects/couple_remote_bag/renders/Leak-check-chin.jpg',quality=93)
