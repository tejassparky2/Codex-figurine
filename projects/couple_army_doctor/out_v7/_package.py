
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import zipfile

d=Path('projects/couple_army_doctor/out_v7')
views=d/'Couple-army-doctor-v7-views.png'
names=['Front','Three-quarter','Officer side','Back','Doctor side']
with Image.open(views) as source:
    sheet=Image.new('RGB',(len(names)*280,474),'#ffffff')
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
    for i,name in enumerate(names):
        left=8+i*488
        tile=source.crop((left,34,left+480,684)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        hit=np.any(np.asarray(tile)<239,axis=2)
        x=np.flatnonzero(hit.any(0))
        y=np.flatnonzero(hit.any(1))
        tile=tile.crop((max(x[0]-15,0),max(y[0]-12,0),min(x[-1]+16,tile.width),min(y[-1]+13,tile.height)))
        tile.thumbnail((264,417),Image.Resampling.LANCZOS)
        sheet.paste(tile,(i*280+(280-tile.width)//2,38))
        draw.text((i*280+140,12),name,fill='#28292a',font=font,anchor='ma')
sheet.save(d/'Couple-army-doctor-v7-preview.png')
files=[
    'Couple-army-doctor-U1-150mm-v7.3mf',
    'Couple-army-doctor-150mm-finish-guide-v7.3mf',
    'Couple-army-doctor-v7-print-card.txt',
    'Couple-army-doctor-v7-preview.png',
    'Couple-army-doctor-v7-face-detail.png',
]
package=d/'Couple-army-doctor-v7-print-pack.zip'
with zipfile.ZipFile(package,'w') as z:
    for name in files: z.write(d/name,name)
with zipfile.ZipFile(package) as z:
    assert z.namelist()==files and z.testzip() is None
print(package.resolve(),package.stat().st_size)

