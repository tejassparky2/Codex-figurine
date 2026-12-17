"""hv.py OUT bride.npz [fast] : her hairline, paint over clay, 4 views round the forehead."""
import sys,time; sys.path[:0]=["scripts","."]; import numpy as np, quick_render as Q; from PIL import Image
P="#E6BAA8,#141416,#F4F4F2,#8D4931,#854C83,#D67842,#EFC13A,#BB1D11".split(","); V,F,L=Q.load([sys.argv[2]]); B=[(50,[4,18,-24,-2,97,113]),(5,[6,24,-27,-10,90,108]),(110,[4,18,-16,4,94,110]),(160,[4,22,-12,6,88,108])]; r=[]
for pal in (P,["#C9C9C6"]*8):
    S=Q.Studio(V,F,L,pal,6 if pal is P else -1); t=time.time(); r.append([S.shot(y,b,900,900,margin=-.02,elev=12,fast=True) for y,b in B]); print("4 pictures %.2f s"%(time.time()-t))
o=Image.new("RGB",(3600,1800)); [o.paste(m,(i*900,j*900)) for j,a in enumerate(r) for i,m in enumerate(a)]; o.save(sys.argv[1],quality=92)
