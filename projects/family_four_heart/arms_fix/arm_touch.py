"""where the supports of the sliced arm (copy 1) touch: the side that shows, the hollow end's inside, the hidden side.  arm_touch.py plate_TAG.npz plate_1.gcode"""
import sys,re,numpy as np, arm_pieces as A
from scipy.spatial import cKDTree
z=np.load(A.O.parent/'ready/w7_arm/boyarm.npz'); V=z['v'].astype(float); F=z['f'].astype(int); n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); a=np.linalg.norm(n,axis=1); n/=a[:,None]+1e-15; a/=2; C=V[F].mean(1)
R=np.random.default_rng(0); samp=lambda q: A.PARTS[q][0][R.permutation(len(A.PARTS[q][0]))[:600000]]
db=cKDTree(samp('boy')).query(C,workers=-1)[0]; dd=cKDTree(samp('dad')).query(C,workers=-1)[0]; sock=db<.45; hid=(np.minimum(db,dd)<.9)&~sock; vis=~sock&~hid
p=np.load(sys.argv[1]); Vp=p['v'].astype(float)[:len(V)]; Cp=Vp[F].mean(1); np_=np.cross(Vp[F[:,1]]-Vp[F[:,0]],Vp[F[:,2]]-Vp[F[:,0]]); np_/=np.linalg.norm(np_,axis=1)[:,None]+1e-15
I=[];M=[];x=y=zz=0;k='';lay=0
for l in open(sys.argv[2],errors='ignore'):
    if l.startswith(';LAYER_CHANGE'): lay+=1
    elif l.startswith(';Z:'): zz=float(l[3:])
    elif l.startswith(';TYPE:'): k=l
    elif l[:2] in ('G0','G1','G2','G3'):
        m=dict((c,float(v)) for c,v in re.findall(r'([XYE])(-?[\d.]+)',l.split(';')[0])); nx,ny=m.get('X',x),m.get('Y',y)
        if m.get('E',0)>0 and lay and np.hypot(nx-x,ny-y)>0:
            t=np.linspace(0,1,max(2,int(np.hypot(nx-x,ny-y)/.15)))[:,None]; q=np.hstack([np.array([x,y])+t*[nx-x,ny-y],np.full((len(t),1),zz)]); (I if 'interface' in k or 'Support' in k else M if 'wall' in k.lower() else []).append(q)
        x,y=nx,ny
I=np.vstack(I);M=np.vstack(M); allV=p['v']; off=(M[:,:2].min(0)+M[:,:2].max(0))/2-(allV[:,:2].min(0)+allV[:,:2].max(0))/2; I[:,:2]-=off
t=cKDTree(I); hit=np.zeros(len(F),bool)
for h in (.1,.2,.3,.4): hit|=t.query(Cp+np_*h+[0,0,.08],workers=-1)[0]<.16
hit&=np_[:,2]<-.1
for q,m in (('side that shows',vis),('inside the hollow end',sock),('hidden side',hid)): print('%-22s total %6.1f mm2, touched %5.1f'%(q,a[m].sum(),a[m&hit].sum()), 'at', C[m&hit].mean(0).round(1) if (m&hit).any() else '-')
np.save(sys.argv[1][:-4]+'_hit.npy',hit)
