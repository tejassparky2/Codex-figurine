"""teeth_pic.py : mouth and face, approved | now, for the owner"""
import sys; sys.path[:0]=['scripts','scripts/qa','projects/coder_six_arms_order55/pieces']; import numpy as np, npz_store, quick_render as Q; from PIL import Image, ImageDraw, ImageFont; from scene import HEX
J='projects/coder_six_arms_order55/'; ft=ImageFont.truetype('arialbd.ttf',38); A=Image.open(J+'approved/order55_look_customer_approved.png').convert('RGB'); w,h=A.size; z=np.load(J+'pieces/man.npz'); l=z['l'].astype(int).copy(); l[l==5]=1; s=Q.Studio(z['v'].astype(np.float32),z['f'].astype(np.int64),l,HEX,-1)
T=[('Approved picture',A.crop((778,535,1022,650)).resize((1200,566))),('3D model now',s.shot(0,[-8.2,9.8,-30,-2,99.5,108],1200,566,elev=2,margin=-.02)),('',A.crop((int(w*.33),int(h*.17),int(w*.67),int(h*.17+w*.34*.86))).resize((1200,1032))),('',s.shot(0,[-26,26,-30,0,92,130],1200,1032,elev=2,margin=-.02))]
o=Image.new('RGB',(2420,60+566+20+1032),'white'); d=ImageDraw.Draw(o)
for i,(n,m) in enumerate(T): o.paste(m,(i%2*1220,60 if i<2 else 646)); d.text((i%2*1220+16,8),n,fill='black',font=ft)
o.save(J+'Order55-Coder-r5-teeth.jpg',quality=93)
