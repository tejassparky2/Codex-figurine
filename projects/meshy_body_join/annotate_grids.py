from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
JOB=Path(__file__).resolve().parent
meta=json.loads((JOB/'grid_lines.json').read_text());font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15)
for name,lines in meta.items():
    im=Image.open(JOB/f'grid_{name}_clay.png');d=ImageDraw.Draw(im)
    for x in lines:
        p=x['pixel']
        if not 0<=p<(1200 if x['kind']=='u' else 1000):continue
        d.line([(p,0),(p,1000)] if x['kind']=='u' else [(0,p),(1200,p)],fill=(120,120,120),width=1)
        d.text((p+2,2) if x['kind']=='u' else (2,p+2),str(x['value']),font=font,fill='white')
    im.save(JOB/f'grid_{name}_annotated.png')
