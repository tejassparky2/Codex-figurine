"""Yours3D on the black film, straight and from the side: with the black plate (hangs 20 mm off the wall) and as loose gold letters (flat on the wall)."""
import json,sys,numpy as np,trimesh,subprocess,os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont
D='projects/studio_wall/w/s/'; I=json.load(open(D+'sign.json'))['pieces']; UP=lambda v:np.c_[v[:,0],-v[:,2],v[:,1]]
def save(n,parts):
    V=np.vstack([v[t].reshape(-1,3) for v,t,l in parts]); L=np.concatenate([np.full(len(t),l) for v,t,l in parts]); np.savez(D+n+'.npz',v=V,f=np.arange(len(V)).reshape(-1,3),l=L)
b=trimesh.creation.box((600,200,4)); wall=(UP(b.vertices+[0,0,-2.1]),b.faces,4); A=[wall]
for p in ('word1','word2','word3'):
    for k,c in enumerate(('black','brown','gold')): z=np.load(f'{D}{p}_{c}.npz'); A.append((UP(z['v']+np.r_[I[p]['centre'],20]),z['f'],k))
save('of_plate',A); z=np.load(D+'f_wall.npz'); g=z['l']==0; save('of_loose',[wall,(z['v'],z['f'][g],2)])
def shot(a): n,s=a; subprocess.run([sys.executable,'scripts/quick_render.py',D+n,D+n+'.npz','--pal','#17171A,#4C2C21,#D9A62E,#F4F4F2,#222225','--shot',s,'--size','1500x700'],check=True,capture_output=True); return Image.open(f"{D}{n}_{s.split(':')[0]}.png").convert('RGB')
im=[shot(a) for a in (('of_plate','a:0'),('of_plate','b:35'),('of_loose','a:0'),('of_loose','b:35'))]
f=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',40); s=Image.new('RGB',(2440,1130),'white'); d=ImageDraw.Draw(s)
for i,(t,k) in enumerate((('With the black plate: floats 2 cm off the wall',0),('Loose gold letters: flat on the wall',2))):
    d.text((i*1230+600,35),t,fill='black',font=f,anchor='mm')
    for j in (0,1): c=im[k+j].crop((90,60,1410,640)).resize((1200,527),Image.LANCZOS); s.paste(c,(i*1230+5,70+j*535))
s.save('projects/studio_wall/Yours3D-on-black-film-plate-or-loose.jpg',quality=90)
