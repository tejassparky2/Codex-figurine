"""mark_parts.py : names on the owner's own photo of the printed holder parts -> renders/Which-part-is-which.jpg"""
from PIL import Image, ImageDraw, ImageFont, ImageOps
i=ImageOps.exif_transpose(Image.open('docs/owner_photos_local_wobble_holders_printed_2026-12-29.jpg')).convert('RGB'); k=i.width/1500; X0,Y0,X1,Y1=250,430,1330,1560; Z=1.5
c=i.crop([int(q*k) for q in (X0,Y0,X1,Y1)]).resize((int((X1-X0)*Z),int((Y1-Y0)*Z)),Image.LANCZOS); d=ImageDraw.Draw(c); f=ImageFont.truetype('arialbd.ttf',34); P=lambda x,y:((x-X0)*Z,(y-Y0)*Z)
def lab(t,at,to):                                                     # label box centre at -> lines to the parts
    a=P(*at); b=d.multiline_textbbox(a,t,font=f,anchor='mm',spacing=6,align='center'); b=(b[0]-14,b[1]-10,b[2]+14,b[3]+12)
    for q in to: e=P(*q); d.line([a,e],fill='white',width=7); d.line([a,e],fill='#0A7A3D',width=4); d.ellipse([e[0]-9,e[1]-9,e[0]+9,e[1]+9],fill='#0A7A3D',outline='white',width=3)
    d.rounded_rectangle(b,12,fill='white',outline='#0A7A3D',width=4); d.multiline_text(a,t,font=f,fill='black',anchor='mm',spacing=6,align='center')
lab('HIS neck (long)',(900,520),[(1090,570)]); lab('HER neck (short)',(1130,1010),[(945,930)]); lab('Spring',(760,790),[(835,862)])
lab('6 lock discs',(400,620),[(470,735),(400,840),(500,890)]); lab('3 head holders\n(1 is a spare)',(790,1090),[(485,1150),(688,1212),(968,1282)])
lab('Test block',(330,1255),[(430,1325)]); lab('3 dots: head holder',(860,1360),[(640,1290)]); lab('2 dots: his neck',(780,1440),[(550,1385)]); lab('1 dot: her neck',(700,1520),[(450,1470)])
c.save('projects/couple_remote_bag/renders/Which-part-is-which.jpg',quality=93); print(c.size)
