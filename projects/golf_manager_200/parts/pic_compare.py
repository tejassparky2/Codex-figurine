"""pic_compare.py : customer's picture beside everything we print, same height"""
from PIL import Image,ImageDraw,ImageFont; J='projects/golf_manager_200/'; F=ImageFont.truetype('arialbd.ttf',52); H=1290
def fit(p,box=None): a=Image.open(p).convert('RGB'); a=a.crop(box) if box else a; return a.resize((round(a.width*H/a.height),H),Image.LANCZOS)
a=fit(J+'input/customer_art.jpg'); b=fit(J+'renders/Golf-scene.jpg'); I=Image.new('RGB',(a.width+b.width+30,H+110),'white'); D=ImageDraw.Draw(I)
for im,x,t in((a,0,"Customer's picture"),(b,a.width+30,'Our printed parts, skin Apricot')): I.paste(im,(x,105)); D.text((x+im.width/2,52),t,font=F,fill='black',anchor='mm')
I.save(J+'renders/Golf-compare.jpg',quality=92); print(I.size)
