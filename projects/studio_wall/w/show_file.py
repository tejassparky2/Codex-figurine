"""Pictures of the letters read back from the print file itself: lying on the A1 plate, and hung on the dark wall (positions of sign.json)."""
import json,sys,os,numpy as np,trimesh,subprocess
from PIL import Image,ImageDraw,ImageFont
f='projects/studio_wall/Y3D-Sign-4-Yours3D-letters-gold-A1.3mf'; D='projects/studio_wall/w/s/'; I=json.load(open(D+'sign.json'))['pieces']
sc=trimesh.load(f); ms=[g for g in sc.dump()]; m=trimesh.util.concatenate(ms); print(len(ms),'pieces, size',m.extents.round(1))
for g in ms: print(g.extents.round(1),g.is_watertight,end=' | ')
UP=lambda v:np.c_[v[:,0],-v[:,2],v[:,1]]
def save(n,parts):
    V=[];F=[];L=[];k=0
    for v,t,l in parts: v=v[t].reshape(-1,3); t=np.arange(len(v)).reshape(-1,3); V.append(v); F.append(t+k); L.append(np.full(len(t),l)); k+=len(v)      # every face its own corners = flat faces, no smeared edges
    np.savez(D+n+'.npz',v=np.vstack(V),f=np.vstack(F),l=np.concatenate(L))
c=(m.bounds[0]+m.bounds[1])/2; c[2]=m.bounds[0][2]; b=trimesh.creation.box((256,256,3)); save('f_plate',[(UP(g.vertices-c),g.faces,0) for g in ms]+[(UP(b.vertices+[0,0,-1.6]),b.faces,1)])
L=[g for g in ms if g.extents[0]>30]; part=[]; left=list(range(7))
for g in L:                                          # which letter is it: by its size
    i=min(left,key=lambda i:abs(g.extents[0]-(I[f'letter{i}']['bounds'][2]-I[f'letter{i}']['bounds'][0]))+abs(g.extents[1]-(I[f'letter{i}']['bounds'][3]-I[f'letter{i}']['bounds'][1]))); left.remove(i)
    q=(g.bounds[0]+g.bounds[1])/2; q[2]=g.bounds[0][2]; part.append((UP(g.vertices-q+np.r_[I[f'letter{i}']['centre'],0]),g.faces,0))
b=trimesh.creation.box((580,190,4)); save('f_wall',part+[(UP(b.vertices+[0,0,-2.1]),b.faces,1)])
for n,pal,sh,sz in (('f_plate','#D9A62E,#8b8d90','a:0','1300x1300'),('f_wall','#D9A62E,#26272B','a:0','2000x900'),('f_wall','#D9A62E,#26272B','b:28','2000x900')): print(subprocess.run([sys.executable,'scripts/quick_render.py',D+n,D+n+'.npz','--pal',pal,'--shot',sh,'--size',sz],capture_output=True,text=True).stdout[-60:])

f=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',40)
def cut(p,pad=0):
    im=Image.open(p).convert('RGB'); a=np.asarray(im).astype(int); m=np.abs(a-a[3,3]).sum(2)>110; r=np.where(m.mean(1)>.35)[0]; c=np.where(m.mean(0)>.25)[0]; return im.crop((max(c[0]-pad,0),max(r[0]-pad,0),min(c[-1]+pad,im.width),min(r[-1]+pad,im.height)))
A,B,C=cut(D+'f_wall_a.png'),cut(D+'f_wall_b.png'),cut(D+'f_plate_a.png'); w=1500; A=A.resize((w,int(A.height*w/A.width))); B=B.resize((w,int(B.height*w/B.width))); h=A.height+B.height+130; C=C.resize((int(C.width*(h-70)/C.height),h-70))
s=Image.new('RGB',(w+C.width+30,h),'white'); d=ImageDraw.Draw(s)
for t,x,y in (('On a dark wall',w/2,32),('From the side: 12 mm thick',w/2,A.height+98),('On the A1 plate (3 rings = wall spacers for the Y)',w+30+C.width/2,32)): d.text((x,y),t,fill='black',font=f,anchor='mm')
s.paste(A,(0,65)); s.paste(B,(0,A.height+130)); s.paste(C,(w+30,70)); s.save('projects/studio_wall/Yours3D-letters-from-the-file.jpg',quality=90)
