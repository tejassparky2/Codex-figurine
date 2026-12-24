import sys; from PIL import Image, ImageDraw, ImageFont
f=lambda n,b=0: ImageFont.truetype('C:/Windows/Fonts/'+('arialbd.ttf' if b else 'arial.ttf'),n); W='projects/spool_clip/w/'
a=Image.open(W+'p5_angle.png').convert('RGB').resize((900,900)); s=Image.open(W+'sect5.png').convert('RGB').crop((0,20,460,830)).resize((511,900))
im=Image.new('RGB',(1440,1040),'white'); im.paste(a,(0,130)); im.paste(s,(915,130)); d=ImageDraw.Draw(im)
d.text((30,24),'New lock: press the filament INTO the slot',font=f(46,1),fill='#111'); d.text((30,84),'between the paws and the belly, towards the spool',font=f(30),fill='#444')
d.text((940,84),'Cut through the clip',font=f(30),fill='#444')
d.line([(925,529),(985,529)],fill='#c02020',width=6); d.polygon([(985,517),(1008,529),(985,541)],fill='#c02020'); 
d.text((1172,752),'spool rim',font=f(24),fill='#3a6ea5')
im.save('projects/spool_clip/SpoolClip-new-lock-picture.jpg',quality=90)
