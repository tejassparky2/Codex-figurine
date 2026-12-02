from pathlib import Path
import numpy as np,trimesh
from PIL import Image,ImageDraw
p=Path(__file__).resolve().parent
out=Image.new('RGB',(1200,960),'white');d=ImageDraw.Draw(out)
for row,n in enumerate(['meshy','tripo']):
 a=np.load(p/'models'/f'{n}_geometry.npz');m=trimesh.Trimesh(a['V'],a['F'],process=False);C=m.triangles_center;rgb=np.load(p/'models'/f'{n}_print_colorfield.npz')['vcol'][m.faces].mean(1)
 for col,(who,box) in enumerate([('mother',(5,35,115,130)),('baby',(25,52,80,95))]):
  x0,x1,z0,z1=box;s=(C[:,0]>x0)&(C[:,0]<x1)&(C[:,2]>z0)&(C[:,2]<z1)&(m.face_normals[:,1]<0);ids=np.flatnonzero(s);ids=ids[np.argsort(-C[ids,1])];im=Image.new('RGB',(600,480),'white');dr=ImageDraw.Draw(im);k=18
  for f in ids:
   q=m.vertices[m.faces[f]];dr.polygon([((x-x0)*k,40+(z1-z)*k) for x,y,z in q],fill=tuple(np.uint8(rgb[f])))
  for x in np.arange(x0,x1+1,2):
   px=(x-x0)*k;dr.line([(px,40),(px,330)],fill=(150,180,180),width=1);dr.text((px,15),str(x),fill='black')
  for z in np.arange(z0,z1+1,2):
   py=40+(z1-z)*k;dr.line([(0,py),(560,py)],fill=(150,180,180),width=1);dr.text((560,py),str(z),fill='black')
  dr.text((20,360),n+' '+who,fill='black');out.paste(im,(col*600,row*480))
out.save(p/'renders'/'bindi_source_grid.png')
