"""pics.py MESH : the owner's pictures of this job (front beside the art, 4 sides, faces) in color_r1/"""
import sys,numpy as np; sys.path[:0]=['scripts','scripts/qa']; import npz_store,quick_render as Q,review_crops as RC; from PIL import Image,ImageDraw,ImageFont
D='projects/couple_hug_brown_blue/'; z=np.load(sys.argv[1]); n,h=RC.hexes(open(D+'color_r1/pal.txt').read().strip()); S=Q.Studio(z['v'].astype('f4'),z['f'].astype('i8'),z['l'].astype(int),h,-1); f=ImageFont.truetype('arial.ttf',34); W=dict(fast=True)
A=Image.open(D+'approved/order53_v1.png').convert('RGB'); H=1400; a=A.resize((int(A.width*H/A.height),H)); I=S.shot(0,None,1000,H,**W); o=Image.new('RGB',(a.width+1000,H+60),'white'); o.paste(a,(0,60)); o.paste(I,(a.width,60)); d=ImageDraw.Draw(o); d.text((20,12),'Approved picture',fill='black',font=f); d.text((a.width+20,12),'Coloured model, spool colours',fill='black',font=f); o.save(D+'color_r1/couple_front.jpg',quality=92)
o=Image.new('RGB',(4*700,960),'white'); d=ImageDraw.Draw(o)
for k,(y,t) in enumerate(((0,'Front'),(90,'His side'),(180,'Back'),(-90,'Her side'))): o.paste(S.shot(y,None,700,900,**W),(k*700,60)); d.text((k*700+20,12),t,fill='black',font=f)
o.save(D+'color_r1/couple_4sides.jpg',quality=92)
o=Image.new('RGB',(3*900,960),'white'); d=ImageDraw.Draw(o)
for k,(y,p,q,t) in enumerate(((0,(1,-14,111),36,'Front'),(-30,(-6,-16,111),28,'Him'),(22,(13,-12,106),26,'Her'))): o.paste(S.shot(y,[p[0]-q,p[0]+q,p[1]-q,p[1]+q,p[2]-q,p[2]+q],900,900,margin=-.25,**W),(k*900,60)); d.text((k*900+20,12),t,fill='black',font=f)
o.save(D+'color_r1/couple_faces.jpg',quality=92)
