"""look.py MESH.npz OUT.jpg name:yaw,elev:x,y,z:half ... : paint close-ups (3 a row) or, with no shots, 8 sides"""
import sys,numpy as np; from pathlib import Path; R=Path(__file__).resolve().parents[3]; sys.path[:0]=[str(R/'scripts'),str(R/'scripts/qa')]
import npz_store,quick_render as Q,review_crops as RC; from PIL import Image,ImageDraw
z=np.load(sys.argv[1]); n,h=RC.hexes((Path(__file__).parent/'b/pal.txt').read_text().strip()); S=Q.Studio(z['v'].astype(np.float32),z['f'].astype(np.int64),z['l'].astype(int),h,n.index('gold') if 'gold' in n else -1); T=[]
if len(sys.argv)>3:
    px=640
    for s in sys.argv[3:]:
        m,ye,p,q=s.split(':'); y,e=map(float,ye.split(',')); p=[float(v) for v in p.split(',')]; q=float(q); T.append((m,S.shot(y,[p[0]-q,p[0]+q,p[1]-q,p[1]+q,p[2]-q,p[2]+q],px,px,margin=-.25,elev=e,fast=True)))
    c,W,H=3,px,px
else:
    W,H=600,760; c=4; T=[(f'yaw {y}',S.shot(y,None,W,H,fast=True)) for y in (0,45,90,135,180,-135,-90,-45)]
o=Image.new('RGB',(c*W,-(-len(T)//c)*H),'white')
for k,(m,i) in enumerate(T): o.paste(i,(k%c*W,k//c*H)); ImageDraw.Draw(o).text((k%c*W+6,k//c*H+4),m,fill='red')
o.save(sys.argv[2],quality=92); print(sys.argv[2],o.size)
