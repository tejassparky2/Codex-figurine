"""plate_map.py plate_1.gcode OUT.png : the plate from above as sliced: tower orange, part blue, supports green, clash red (2026-12-22: set_tower_back.py --check called a clear tower an overlap, it counted wipe moves)"""
import re,sys,numpy as np
from collections import defaultdict
from PIL import Image
g=sys.argv[1]; typ=None; x=y=0.; lay=0; occ=defaultdict(lambda: np.zeros((280,280),bool)); first={}
for ln in open(g,errors='ignore'):
    if ln.startswith(';LAYER_CHANGE'): lay+=1; continue
    if ln.startswith(';TYPE:'): typ=ln[6:].strip(); continue
    if ln.startswith(('G1','G0','G2','G3')):
        m=dict((k,float(v)) for k,v in re.findall(r'([XYE])(-?[\d.]+)',ln.split(';')[0])); nx,ny=m.get('X',x),m.get('Y',y)
        if m.get('E',0)>0 and ('X' in m or 'Y' in m) and lay>0:
            n=max(2,int(max(abs(nx-x),abs(ny-y))*2)); t=np.linspace(0,1,n); i=(x+(nx-x)*t).astype(int).clip(0,279); j=(y+(ny-y)*t).astype(int).clip(0,279); k='tower' if typ=='Prime tower' else ('support' if typ and 'upport' in typ else 'model'); occ[k][i,j]=True
            if k=='tower': first.setdefault(typ,[]).append((lay,len(t),x,y,nx,ny))
        x,y=nx,ny
im=np.full((280,280,3),255,'u1'); im[occ['support']]=(120,200,120); im[occ['model']]=(90,90,200); im[occ['tower']]=(230,120,30); im[occ['tower']&(occ['model']|occ['support'])]=(255,0,0)
Image.fromarray(np.flipud(im.transpose(1,0,2))).resize((840,840),0).save(sys.argv[2])
for k,o in occ.items():
    if not o.any(): continue
    i,j=np.nonzero(o); print(k,'X',i.min(),i.max(),'Y',j.min(),j.max(),'cells',o.sum())
print('overlap cells',(occ['tower']&(occ['model']|occ['support'])).sum(),'keep-out front-right',(sum(occ.values())>0)[190:,:80].sum())
T=[q for q in first.get('Prime tower',[]) if max(q[2],q[4])>75]; print('tower lines right of X75:',len(T),T[:4])
