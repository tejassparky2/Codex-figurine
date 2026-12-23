"""eye_pic.py : before | now | approved, for the owner"""
import sys; sys.path[:0]=['scripts','scripts/qa','projects/coder_six_arms_order55/pieces']; import numpy as np, npz_store, quick_render as Q; from PIL import Image, ImageDraw, ImageFont; from scene import HEX
J='projects/coder_six_arms_order55/'; ft=ImageFont.truetype('arialbd.ttf',34); T=[]; A=Image.open(J+'approved/order55_look_customer_approved.png').convert('RGB'); w,h=A.size
for n,p in (('Before',J+'color_r1/work/man_r2.npz'),('Now: irises 10 % smaller',J+'pieces/man.npz')):
    z=np.load(p); l=z['l'].astype(int).copy(); l[l==5]=1; s=Q.Studio(z['v'].astype(np.float32),z['f'].astype(np.int64),l,HEX,-1); T.append((n,s.shot(0,[-26,26,-30,0,92,130],1000,860,elev=2,margin=-.02)))
T.append(('Approved picture',A.crop((int(w*.33),int(h*.17),int(w*.67),int(h*.17+w*.34*.86))).resize((1000,860)))); o=Image.new('RGB',(3000,916),'white'); d=ImageDraw.Draw(o)
for i,(n,m) in enumerate(T): o.paste(m,(i*1000,56)); d.text((i*1000+16,8),n,fill='black',font=ft)
o.save(J+'Order55-Coder-r3-eyes.jpg',quality=93)
