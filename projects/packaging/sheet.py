"""sheet.py : all parts on one look-at picture (cut size, bleed cut off)"""
from pathlib import Path; from PIL import Image, ImageDraw
W=Path(__file__).resolve().parent/'w'; mm=300/25.4
def cut(n): im=Image.open(W/n).convert('RGB'); b=round(3*mm); return im.crop((b,b,im.width-b,im.height-b))
s=cut('Yours3D-sticker-round-80mm-1.png'); m=Image.new('L',(s.width*3,)*2,0); ImageDraw.Draw(m).ellipse([0,0,s.width*3-1,s.width*3-1],fill=255); m=m.resize(s.size,Image.LANCZOS)
f,b,k,q=[cut(n) for n in ('Card-Arjun-1.png','Card-Arjun-2.png','Yours3D-thank-you-card-blank-name-2.png','Seal-Arjun-1.png')]
o=Image.new('RGB',(3490,2760),'#d9d6d0'); o.paste(f,(70,70)); o.paste(b,(1780,70)); o.paste(k,(70,1430)); o.paste(s,(1780,1440),m); o.paste(q.resize((round(q.width*.62),round(q.height*.62)),Image.LANCZOS),(2770,1780)); o.save(W.parent/'Packaging-parts.jpg',quality=90); print(o.size)
