"""pic_skin.py : customer's picture | skin Apricot | skin Matte Beige, trousers Light Beige, true spool colours (the A/B sheet of 31 Dec 18:04 drew the skin as shiny metal: gold index 0 = skin)"""
import sys; sys.path[:0]=['scripts']; import numpy as np,quick_render as Q; from PIL import Image,ImageDraw,ImageFont; J='projects/golf_manager_200/'; z=np.load(J+'parts/a/scene.npz'); Q.shine(.25); F=ImageFont.truetype('arialbd.ttf',46); W,H=860,1300; I=Image.new('RGB',(3*W+40,H+100),'white'); D=ImageDraw.Draw(I)
a=Image.open(J+'input/customer_art.jpg').convert('RGB'); w,h=a.size; a=a.crop((int(.355*w),0,int(.355*w+.86*h*W/H),int(.86*h))).resize((W,H),Image.LANCZOS); T=[("Customer's picture",a)]
for t,c in(('Skin Apricot (your choice)','#E6BAA8'),('Skin Matte Beige','#C1A084')): T.append((t,Q.Studio(z['v'].astype('f4'),z['f'],z['l'],[c,'#17171A','#F4F4F2','#01387B','#D7CAAB','#E8B923','#4C2C21','#A9B1B5','#8D4931','#19A83A','#C8102E'],5).shot(0,[-52,48,-50,50,28,228],W,H,elev=4,margin=.0)))
for i,(t,p) in enumerate(T): I.paste(p,(i*(W+20),95)); D.text((i*(W+20)+W/2,47),t,font=F,fill='black',anchor='mm')
I.save(J+'renders/Golf-skin-true-colours.jpg',quality=92)
