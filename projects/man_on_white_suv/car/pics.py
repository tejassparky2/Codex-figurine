from PIL import Image,ImageDraw,ImageFont,ImageChops
J='projects/man_on_white_suv/'; W=J+'car/w/'; F=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',42); w,h=1300,870
r=Image.open(J+'car/ref/side.png').convert('RGB'); o=Image.new('RGB',(2*w,3*(h+74)),'white'); d=ImageDraw.Draw(o)
L=[(r,'Side view from ChatGPT'),(Image.open(W+'fin_side.png').convert('RGB'),'Our 3D model, side'),(Image.open(J+'art/suv_car_flat1.png').convert('RGB').crop((0,500,1024,1500)),'Customer picture, front'),(Image.open(W+'fin_front.png').convert('RGB'),'Our 3D model, front'),(Image.open(W+'fin_q.png').convert('RGB'),'Our 3D model, corner'),(Image.open(W+'fin_b.png').convert('RGB'),'Our 3D model, back')]
for i,(im,t) in enumerate(L):
    k=min(w/im.width,h/im.height); im=im.resize((int(im.width*k),int(im.height*k)),Image.LANCZOS); x=(i%2)*w; y=(i//2)*(h+74); o.paste(im,(x+(w-im.width)//2,y+74+(h-im.height)//2)); d.text((x+w//2,y+38),t,font=F,fill=(20,20,20),anchor='mm')
o.save(J+'renders/Car-real-SUV.jpg',quality=92)
