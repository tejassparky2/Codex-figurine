"""teeth_cmp.py OUT MESH ... : approved mouth above each model's mouth, same scale"""
import sys; sys.path[:0]=['scripts','scripts/qa','projects/coder_six_arms_order55/pieces']; import numpy as np, npz_store, quick_render as Q; from PIL import Image; from scene import HEX
A=Image.open('projects/coder_six_arms_order55/approved/order55_look_customer_approved.png').convert('RGB').crop((778,535,1022,650)).resize((1700,800)); T=[A]
for n in sys.argv[2:]: z=np.load(n); s=Q.Studio(z['v'].astype(np.float32),z['f'].astype(np.int64),z['l'].astype(int),HEX,-1); T.append(s.shot(0,[-8.2,9.8,-30,-2,99.5,108],1700,800,elev=2,margin=-.02,fast=True))
o=Image.new('RGB',(1700,800*len(T))); [o.paste(t,(0,800*i)) for i,t in enumerate(T)]; o.save(sys.argv[1],quality=92)
