"""support_map.py plate_1.gcode CENTRE_X CENTRE_Y OUT.png : where supports stand (grey) and touch (red), seen from the side and from the front; table per 5 mm height.  Centre = 128 128 on the A1, 135 135 on the U1."""
import re,sys,numpy as np,cv2
g,ox,oy,out=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),sys.argv[4]; ft='';x=y=z=0.;S=[];I=[]
for l in open(g,errors='ignore'):
    if l.startswith((';TYPE:','; FEATURE:')): ft=l.split(':',1)[1].strip(); continue
    if l.startswith((';Z:','; Z_HEIGHT:')): z=float(l.split(':')[1]); continue
    if l[:3] not in('G0 ','G1 ','G2 ','G3 '): continue
    p=dict(re.findall(r'([XYE])(-?[\d.]+)',l)); nx,ny=float(p.get('X',x)),float(p.get('Y',y)); d=np.hypot(nx-x,ny-y)
    if float(p.get('E',0))>0 and d>0 and 'upport' in ft: (I if 'nterface' in ft else S).append((x-ox,y-oy,nx-ox,ny-oy,z))
    x,y=nx,ny
def pts(L): a=np.array(L); n=6; t=np.linspace(0,1,n); return np.concatenate([np.c_[a[:,0]+(a[:,2]-a[:,0])*k,a[:,1]+(a[:,3]-a[:,1])*k,a[:,4]] for k in t])
s,i=pts(S),pts(I); print('support height',s[:,2].min(),s[:,2].max(),'interface area about %.0f mm2'%(sum(np.hypot(a[2]-a[0],a[3]-a[1]) for a in I)*.42/2))
k=np.round(i[:,2]/5)*5
for z0 in np.unique(k): m=i[k==z0]; print('z %3.0f'%z0,len(m),'x',np.percentile(m[:,0],[2,50,98]).round(0),'y',np.percentile(m[:,1],[2,50,98]).round(0))
q=4; H=int(100*q); im=np.full((H,2*160*q,3),255,np.uint8)
for P_,c in ((s,(200,190,180)),(i,(40,40,230))): cv2.polylines; im[(H-1-(P_[:,2]*q)).clip(0,H-1).astype(int),((P_[:,1]+80)*q).clip(0,160*q-1).astype(int)]=c; im[(H-1-(P_[:,2]*q)).clip(0,H-1).astype(int),((P_[:,0]+80)*q).clip(0,160*q-1).astype(int)+160*q]=c
cv2.imwrite(out,im)
