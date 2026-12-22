"""solid_inside.py plate_1.gcode MESH.npz TILT --box x0,x1,y0,y1,z0,z1 [...] : what really fills a limb in the slice (model coordinates, before the tilt): mm of walls, solid and sparse infill"""
import sys,re,argparse,numpy as np
a=argparse.ArgumentParser(); a.add_argument('g');a.add_argument('m');a.add_argument('tilt',type=float);a.add_argument('--box',action='append',required=True);a=a.parse_args()
n=np.load(a.m)['v'].astype(float); c,s=np.cos(np.radians(a.tilt)),np.sin(np.radians(a.tilt)); R=np.array([[1,0,0],[0,c,s],[0,-s,c]]); T=n@R; x=y=z=0;k='';lay=0;P=[];K=[];N={}
for l in open(a.g,errors='ignore'):
    if l.startswith(';LAYER_CHANGE'): lay+=1
    elif l.startswith(';Z:'): z=float(l[3:])
    elif l.startswith(';TYPE:'): k=N.setdefault(l[6:].strip(),len(N))
    elif l[:2] in('G0','G1','G2','G3'):
        q=dict((u,float(v)) for u,v in re.findall(r'([XYE])(-?[\d.]+)',l.split(';')[0])); nx,ny=q.get('X',x),q.get('Y',y)
        if q.get('E',0)>0 and lay and ('X' in q or 'Y' in q): P.append(((x+nx)/2,(y+ny)/2,z,np.hypot(nx-x,ny-y))); K.append(k)
        x,y=nx,ny
P=np.array(P);K=np.array(K);w=np.isin(K,[v for t,v in N.items() if t.lower()=='outer wall']); assert w.any(),N
off=(P[w][:,:2].min(0)+P[w][:,:2].max(0))/2-(T[:,:2].min(0)+T[:,:2].max(0))/2; Q=P[:,:3].copy(); Q[:,:2]-=off; Q[:,2]+=T[:,2].min(); U=Q@R.T
for b in a.box:
    b0=np.array([float(v) for v in b.split(',')]).reshape(3,2); m=((U>b0[:,0])&(U<b0[:,1])).all(1); print(b,{t:round(float(P[m&(K==v),3].sum())) for t,v in N.items() if (m&(K==v)).any()})
