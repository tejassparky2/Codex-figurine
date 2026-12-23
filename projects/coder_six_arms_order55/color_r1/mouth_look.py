"""mouth_look.py OUT.jpg MESH ... : approved mouth, then paint and clay of each mesh from the front, 40 deg right / left and below"""
import sys; sys.path[:0]=['scripts','scripts/qa','projects/coder_six_arms_order55/pieces']; import numpy as np, npz_store, quick_render as Q; from PIL import Image, ImageDraw; from scene import HEX
W,H=900,520; A=Image.open('projects/coder_six_arms_order55/approved/order55_look_customer_approved.png').convert('RGB'); w,h=A.size; rows=[]
for n in sys.argv[2:]:
    z=np.load(n)
    for tag,l in (('paint',z['l'].astype(int)),('clay',np.full(len(z['f']),5))):
        s=Q.Studio(z['v'].astype(np.float32),z['f'].astype(np.int64),l,HEX,-1); rows.append([(f'{n[-12:]} {tag} {a}',s.shot(y,[-11,11,-30,-2,99,109],W,H,elev=e,margin=-.02,fast=True)) for a,y,e in (('front',0,0),('his right',40,0),('his left',-40,0),('below',0,-35))])
o=Image.new('RGB',(4*W,(len(rows)+1)*H),'white'); o.paste(A.crop((int(w*.40),int(h*.245),int(w*.60),int(h*.245+w*.2*H/W))).resize((W,H)),(0,0)); d=ImageDraw.Draw(o)
for j,r in enumerate(rows):
    for i,(n,m) in enumerate(r): o.paste(m,(i*W,(j+1)*H)); d.text((i*W+8,(j+1)*H+6),n,fill='red')
o.save(sys.argv[1],quality=90)
