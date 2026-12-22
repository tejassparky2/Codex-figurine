"""toolpath_side.py plate_1.gcode OUT.png [--x0 X0 --x1 X1] : draws the sliced print itself from the front and the side (blue = part, green = support, orange = brim / tower, purple = support interface).
Shows how a small part really stands on the plate; prints the mm of each kind on the first layer."""
import re,sys,numpy as np,argparse
from PIL import Image
a=argparse.ArgumentParser(); a.add_argument('g'); a.add_argument('out'); a.add_argument('--x0',type=float,default=-1e9); a.add_argument('--x1',type=float,default=1e9); a.add_argument('--px',type=float,default=22); a=a.parse_args()
C={'model':(80,90,205),'support':(110,195,110),'interface':(150,60,170),'brim':(235,140,50)}
def kind(t): return 'interface' if 'interface' in t else 'support' if 'upport' in t else 'brim' if ('Brim' in t or 'Skirt' in t or 'tower' in t) else 'model'
P=[];x=y=z=0.;k='model';lay=0;L1={}
for l in open(a.g,errors='ignore'):
    if l.startswith(';LAYER_CHANGE'): lay+=1; continue
    if l.startswith(';Z:'): z=float(l[3:]); continue
    if l.startswith(';TYPE:'): k=kind(l[6:].strip()); continue
    if l[:2] in ('G0','G1','G2','G3'):
        m=dict((c,float(v)) for c,v in re.findall(r'([XYE])(-?[\d.]+)',l.split(';')[0])); nx,ny=m.get('X',x),m.get('Y',y)
        if m.get('E',0)>0 and lay and ('X' in m or 'Y' in m):
            if a.x0<min(x,nx) and max(x,nx)<a.x1: P.append((x,y,nx,ny,z,k))
            if lay==1: L1[k]=L1.get(k,0)+np.hypot(nx-x,ny-y)
        x,y=nx,ny
print('first layer mm',{q:round(v) for q,v in L1.items()}); A=np.array([p[:5] for p in P]); K=np.array([p[5] for p in P]); s=a.px; ims=[]
for ax,dep,sg in ((0,1,1),(1,0,-1)):
    lo=min(A[:,ax].min(),A[:,ax+2].min())-1; w=int((max(A[:,ax].max(),A[:,ax+2].max())+1-lo)*s); h=int((A[:,4].max()+1)*s); im=np.full((h,w,3),255,'u1')
    for i in np.argsort(-sg*(A[:,dep]+A[:,dep+2]),kind='stable'):
        u0,u1=sorted((A[i,ax],A[i,ax+2])); zz=A[i,4]; dp=(A[i,dep]-A[:,dep].min())/(np.ptp(A[:,dep])+1e-9); c=np.array(C[K[i]])*(1-.35*(dp if sg>0 else 1-dp))
        im[max(0,h-int(zz*s)):max(1,h-int((zz-.13)*s)),int((u0-lo-.2)*s):int((u1-lo+.2)*s)+1]=c
    ims.append(im)
H=max(i.shape[0] for i in ims); o=np.full((H,sum(i.shape[1] for i in ims)+20,3),255,'u1'); q=0
for i in ims: o[H-i.shape[0]:,q:q+i.shape[1]]=i; q+=i.shape[1]+20
Image.fromarray(o).save(a.out)
