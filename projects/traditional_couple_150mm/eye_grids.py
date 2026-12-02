from pathlib import Path
import sys,numpy as np
from PIL import ImageDraw
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts'))
import mesh3mf,render_3mf
JOB=Path(__file__).resolve().parent
t=mesh3mf.read_3mf(JOB/'models/traditional_couple_150mm_6color.3mf')
pal=np.array([[int(h[j:j+2],16) for j in [1,3,5]] for h in t.colorgroup])
for angle in [0,90,270]:
    im=render_3mf.render_view(t.mesh.vertices,t.mesh.triangles,pal[t.mesh.face_color_index],angle,1400,1000,22,np.array([0,0,124]),.1,1)
    d=ImageDraw.Draw(im);scale=1000*.44/22
    for x in range(-30,31):
        px=700+x*scale; d.line([(px,0),(px,1000)],fill=(180,180,180),width=1)
        d.text((px+2,5),str(x),fill='black')
    for z in range(101,148):
        py=500-(z-124)*scale;d.line([(0,py),(1400,py)],fill=(180,180,180),width=1)
        d.text((5,py+2),str(z),fill='black')
    im.save(JOB/'models'/f'eye_grid_{angle}.png')
