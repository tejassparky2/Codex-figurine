"""eye_look.py OUT.jpg MESH ... : both eyes from the front, paint and clay under each other"""
import sys; sys.path[:0]=['scripts','scripts/qa','projects/coder_six_arms_order55/pieces']; import numpy as np, npz_store, quick_render as Q; from PIL import Image, ImageDraw; from scene import HEX
T=[]
for n in sys.argv[2:]:
    z=np.load(n)
    for tag,l in (('paint',z['l'].astype(int)),('clay',np.full(len(z['f']),5))):
        s=Q.Studio(z['v'].astype(np.float32),z['f'].astype(np.int64),l,HEX,-1); T.append((n[-12:]+' '+tag,s.shot(0,[-15,15,-30,-2,113,121],1500,430,elev=4,margin=0,fast=True)))
o=Image.new('RGB',(1500,430*len(T)),'white')
for i,(n,m) in enumerate(T): o.paste(m,(0,i*430)); ImageDraw.Draw(o).text((8,i*430+6),n,fill='red')
o.save(sys.argv[1],quality=92)
