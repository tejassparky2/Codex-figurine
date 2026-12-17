"""tz.py OUT bride.npz : her right temple zoomed, grazing views like the owner's circle (yaw 48 / 70 / 95 / 125), paint over clay, pixel grid."""
import sys; sys.path[:0]=["scripts","."]; import numpy as np, quick_render as Q; from PIL import Image, ImageDraw
P="#E6BAA8,#141416,#F4F4F2,#8D4931,#854C83,#D67842,#EFC13A,#BB1D11".split(","); V,F,L=Q.load([sys.argv[2]]); B=[8,18,-9,1,91,106]; o=Image.new("RGB",(4000,2000)); d=ImageDraw.Draw(o)
for j,(p,g) in enumerate(((P,6),(["#C9C9C6"]*8,-1))):
    S=Q.Studio(V,F,L,p,g)
    for i,y in enumerate((48,70,95,125)):
        o.paste(S.shot(y,B,1000,1000,margin=-.02,elev=7,fast=True),(i*1000,j*1000))
        for k in range(0,1000,100): d.text((i*1000+k,j*1000+2),str(k),fill=(0,120,255)); d.text((i*1000+2,j*1000+k),str(k),fill=(0,120,255)); d.line([(i*1000+k,j*1000),(i*1000+k,j*1000+999)],fill=(120,170,230)); d.line([(i*1000,j*1000+k),(i*1000+999,j*1000+k)],fill=(120,170,230))
o.save(sys.argv[1],quality=92)
